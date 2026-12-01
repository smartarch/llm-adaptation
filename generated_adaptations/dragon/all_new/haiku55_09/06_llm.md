## Diagnosis

The remaining required failures all come from one cause: the Dragon is not killed within 30 steps. The optional failures point the same way. Warriors sent to the Cave sometimes returned before they had attacked twice, and the no-warrior case went unfixed for too long. Damage output is too low and arrives too late.

The main levers are:

1. **Economy first.** A farmer costs 10 wheat and yields 5 wheat per step, so it pays back in about 2 steps. Spawning farmers early compounds wheat income, which funds the warriors later.
2. **Warriors for damage.** Warriors deal 3 damage per attack, so once wheat is available, spawn them and keep them attacking.
3. **Longer Cave stays.** The previous return threshold of 3 wasted attack steps. A villager can go 5 steps without eating and still avoid starvation (starvation starts at 6). A return threshold of 4 gives each attacker one spare step: the trip back takes one step, and the meal is eaten on arrival, so the counter resets before it reaches 6.
4. **Late farmer attacks.** Near the end, farmers add damage even though they are weaker. Sending them to the Cave from around step 18 adds DPS when wheat matters less.
5. **Warrior coverage.** If no warriors are alive, fresh farmers attack so the fight continues, and a warrior spawn is prioritised.

**Village**
- Feed hungry villagers (`steps_since_meal >= 2`) first, within the wheat budget.
- Reserve wheat for meals due next step.
- Spawn from fed, non-eating villagers. Early on (step ≤ 10) prefer farmers for economy. Otherwise prefer warriors. Fall back to the other type when wheat only covers that one.
- Fresh warriors go to the Cave. Fresh farmers go to the Cave if no warriors remain or it is late. Everyone else farms.

**Cave**
- Return to the Village at `steps_since_meal >= 4`.
- Attack otherwise.

Every component is still assigned exactly once.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-strike strategy.
    - Early: spawn farmers to grow wheat income (they pay back in ~2 steps).
    - Later: spawn warriors for damage (3 per attack).
    - Cave: attack, returning to eat when hunger reaches 4 steps (starvation at 6).
    - Late game: farmers also join the attack to add damage.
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
    LATE_STEP = 18                 # from this step on, fresh farmers also attack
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

        # 2) Reserve wheat for the meals due next step.
        reserve = sum(1 for c in remaining if c.steps_since_meal >= 1) + self.RESERVE_BUFFER

        # 3) Spawn from fed, non-eating villagers.
        spawn_pool = [c for c in remaining if c.steps_since_meal <= self.FRESH_STEPS]
        if len(spawn_pool) >= self.SPAWN_GROUP_SIZE:
            n_farmers = len(environment.farmers)
            can_warrior = budget - reserve >= self.WARRIOR_COST
            can_farmer = budget - reserve >= self.FARMER_COST
            early_farmer = (
                step <= self.FARMER_PHASE_END and n_farmers < self.MAX_EARLY_FARMERS
            )

            choice = None
            if early_farmer and can_farmer:
                choice = "spawn farmer"
            elif can_warrior:
                choice = "spawn warrior"
            elif can_farmer:
                choice = "spawn farmer"

            if choice is not None:
                cost = self.WARRIOR_COST if choice == "spawn warrior" else self.FARMER_COST
                for c in spawn_pool[:self.SPAWN_GROUP_SIZE]:
                    assigned[c] = choice
                budget -= cost

        remaining = [c for c in components if c not in assigned]

        # 4) Fresh warriors attack; fresh farmers attack if no warriors exist or late game.
        no_warriors = len(environment.warriors) == 0
        late = step >= self.LATE_STEP
        for c in remaining:
            fresh = c.steps_since_meal <= self.FRESH_STEPS
            if fresh and (c.role == "Warrior" or no_warriors or late):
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