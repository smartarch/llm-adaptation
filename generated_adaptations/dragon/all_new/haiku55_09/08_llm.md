## Diagnosis

The latest run has three distinct problems:

1. **Wheat reserve too small.** The reserve counted only villagers in the Village. Warriors returning from the Cave also need a meal on arrival, and spawns could still drain the stock below next step's requirement. The reserve now counts both groups.
2. **Starvation.** Brian starved because spawning consumed the wheat that his meal needed. Spawning now only happens when wheat covers the next step's meals plus the spawn cost.
3. **No warriors.** When no warriors existed, the spawn logic often chose farmers during the early phase, so the fight stalled. A warrior spawn is now preferred whenever no warriors are alive and wheat allows.

I also removed the late-game rule that sent farmers to the Cave. It violated the "stay in the Village" hint, and farmers deal only 1 damage, so they add little. Farmers now stay on the farm. Their 5 wheat per step funds warrior spawns, which are the real damage source.

**Village**
- Feed hungry villagers first, within the wheat budget.
- Reserve wheat for next step: all unassigned Village villagers with at least 1 step since their last meal, plus Cave villagers with at least 2 steps, plus a buffer of 1.
- Spawn from fed villagers that are not eating. Warriors are preferred unless the early-game farmer phase applies and warriors are unaffordable.
- Fresh warriors attack. Everyone else farms.

**Cave**
- Return to the Village at `steps_since_meal >= 4`, so the trip and meal finish before starvation at 6.
- Attack otherwise.

Every component is still assigned exactly once.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-strike strategy with a meal-safe wheat reserve.
    - Feed hungry villagers first, within the wheat budget.
    - Reserve wheat for next step's meals (Village and Cave villagers).
    - Spawn farmers early for economy, warriors for damage (always when no warriors live).
    - Only fresh warriors attack; farmers stay on the farm to fund spawns.
    - Cave: attack, returning to eat at hunger 4 (starvation at 6).
    Every component is assigned exactly once.
    """

    EAT_THRESHOLD_VILLAGE = 2      # eat when this many steps have passed without a meal
    RETURN_THRESHOLD_CAVE = 4      # return to eat when this many steps have passed
    FRESH_STEPS = 1                # villagers this fresh may be spawned or sent to the Cave
    WARRIOR_COST = 12
    FARMER_COST = 10
    SPAWN_GROUP_SIZE = 2
    RESERVE_BUFFER = 1
    FARMER_PHASE_END = 10          # early steps: prefer farmers for economy
    MAX_EARLY_FARMERS = 6          # stop preferring farmer spawns beyond this count

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        assigned = {}

        # 1) Feed hungry villagers, most hungry first, within the wheat budget.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1:
                assigned[c] = "eat"
                budget -= 1

        remaining = [c for c in components if c not in assigned]

        # 2) Reserve wheat for meals due next step:
        #    Village villagers that will be hungry, plus Cave villagers returning soon.
        village_demand = sum(1 for c in remaining if c.steps_since_meal >= 1)
        cave_demand = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 2
        )
        reserve = village_demand + cave_demand + self.RESERVE_BUFFER

        # 3) Spawn from fed, non-eating villagers when wheat covers the reserve.
        spawn_pool = [c for c in remaining if c.steps_since_meal <= self.FRESH_STEPS]
        if len(spawn_pool) >= self.SPAWN_GROUP_SIZE:
            n_farmers = len(environment.farmers)
            no_warriors = len(environment.warriors) == 0
            can_warrior = budget - reserve >= self.WARRIOR_COST
            can_farmer = budget - reserve >= self.FARMER_COST
            early_farmer = (
                step <= self.FARMER_PHASE_END
                and n_farmers < self.MAX_EARLY_FARMERS
                and not no_warriors
            )

            choice = None
            if early_farmer and can_farmer:
                choice = "spawn farmer"
            elif can_warrior:
                choice = "spawn warrior"
            elif can_farmer and not no_warriors:
                choice = "spawn farmer"

            if choice is not None:
                cost = self.WARRIOR_COST if choice == "spawn warrior" else self.FARMER_COST
                for c in spawn_pool[:self.SPAWN_GROUP_SIZE]:
                    assigned[c] = choice
                budget -= cost

        remaining = [c for c in components if c not in assigned]

        # 4) Fresh warriors attack; everyone else farms.
        for c in remaining:
            if c.role == "Warrior" and c.steps_since_meal <= self.FRESH_STEPS:
                assigned[c] = "cave"
            else:
                assigned[c] = "farm"

        # 5) Apply exactly one group per component.
        for c in components:
            environment.assign_group(c, assigned[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```