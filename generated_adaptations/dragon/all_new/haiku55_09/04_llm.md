## Diagnosis

The failures come from three bugs in the previous version:

1. **Overspending wheat on meals.** I assigned "eat" to every hungry villager without checking the stock, so the game rejected the assignments when wheat ran out.
2. **Unassigned villagers.** The spawn-selection fallback could pick villagers that were already removed from `remaining`, so some components never got a group.
3. **Wheat reserve.** I spawned without keeping wheat for the meals due in the next step, so villagers starved.

The win rate was 0% because starvation and the wheat shortfall killed the workforce before the Dragon was damaged enough.

## Revised strategy

**Village**
- Track a local wheat budget. Villagers with `steps_since_meal >= 2` eat first, most-hungry first, and each meal reduces the budget by 1. If the budget is empty, the hungry villager farms instead, which keeps the assignment valid.
- Compute a reserve equal to the number of villagers who will need a meal next step, plus a buffer of one.
- Spawn only from fed villagers (`steps_since_meal <= 1`) that were not assigned to eat. Spawn a warrior pair if the budget minus reserve covers 12 wheat, and a farmer pair if it covers 10. Spawn choices are made from a single candidate list, so no villager is assigned twice.
- Fresh warriors (`steps_since_meal <= 1`) go to the Cave. Everyone else farms. If there are no warriors at all, fresh farmers also go to the Cave so the fight can continue.
- Every component is assigned exactly once, using a dict that is filled first and then applied to all components.

**Cave**
- Villagers with `steps_since_meal >= 3` return to the Village, so they reach the food before the 6-step limit.
- Everyone else attacks. Farmers in the Cave attack only when no warriors exist, which keeps the weaker unit out of the fight when it is not needed.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware 'feed-then-strike' strategy.
    - Village: feed hungry villagers within the wheat budget, keep a wheat reserve
      for next step's meals, spawn when affordable, send fresh warriors to attack.
    - Cave: attack, but return villagers to eat before they can starve.
    Every component is assigned exactly once.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat when this many steps have passed without a meal
    RETURN_THRESHOLD_CAVE = 3     # return to the village to eat at this many steps
    FRESH_STEPS = 1               # villagers this fresh may be spawned or sent to the Cave
    WARRIOR_COST = 12
    FARMER_COST = 10
    SPAWN_GROUP_SIZE = 2
    RESERVE_BUFFER = 1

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
            # otherwise the villager is left unassigned here and farms below

        remaining = [c for c in components if c not in assigned]

        # 2) Reserve wheat for the meals due next step.
        reserve = sum(1 for c in remaining if c.steps_since_meal >= 1) + self.RESERVE_BUFFER

        # 3) Spawn from fed villagers that are not eating.
        spawn_pool = [c for c in remaining if c.steps_since_meal <= self.FRESH_STEPS]
        spawn_group = []
        if len(spawn_pool) >= self.SPAWN_GROUP_SIZE:
            if budget - reserve >= self.WARRIOR_COST:
                spawn_group = spawn_pool[:self.SPAWN_GROUP_SIZE]
                for c in spawn_group:
                    assigned[c] = "spawn warrior"
                budget -= self.WARRIOR_COST
            elif budget - reserve >= self.FARMER_COST:
                spawn_group = spawn_pool[:self.SPAWN_GROUP_SIZE]
                for c in spawn_group:
                    assigned[c] = "spawn farmer"
                budget -= self.FARMER_COST

        remaining = [c for c in components if c not in assigned]

        # 4) Fresh warriors attack; if no warriors exist, fresh farmers attack instead.
        no_warriors = len(environment.warriors) == 0
        for c in remaining:
            fresh = c.steps_since_meal <= self.FRESH_STEPS
            if fresh and (c.role == "Warrior" or no_warriors):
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