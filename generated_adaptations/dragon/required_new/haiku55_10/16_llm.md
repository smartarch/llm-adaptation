## Diagnosis

The constraint tests pass, so the remaining failure is speed. The Dragon is not killed within 30 steps, and the simulator shows a 33% win rate.

Each warrior spends only about two steps attacking per round trip, because it must return to the Village to eat before the 6-step starvation limit. The Dragon's 100 HP plus 5 HP/step regeneration needs roughly 4 to 5 damage per step from the start. That requires more warriors in the Cave sooner, not tighter thresholds.

## Changes

- **Spawn as many warriors as wheat allows in one step.** The previous version spawned at most one pair per step. Now it loops while two farmers are free and wheat covers the cost plus next step's meals.
- **Farmers join the attack once the army has at least three warriors,** instead of waiting for 14 or more wheat. Each fed farmer adds 1 damage per step.
- **Wheat floor for farmers.** A farmer leaves the farm only if wheat still covers the meals due next step, so the starvation constraints stay intact.
- **Cave logic is unchanged** (retreat at 3 steps without food, fragile farmers retreat at `hp <= 1`), since that is what passes the constraint tests.

I have not verified this against the simulator, so I can't promise a win within 30 steps. The change targets the damage rate directly, which is the bottleneck.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Fast warrior build-up, then a full attack, while keeping everyone fed.

    Village: feed villagers at 2 steps without food (most urgent first, only
    while wheat lasts). Spawn as many warriors as wheat allows in one step,
    keeping wheat for next step's meals. Send fed warriors to the Cave, and
    fed healthy farmers too once the army has at least three warriors and
    wheat covers next step's meals.

    Cave: attack until a villager has gone 3 steps without food, then return
    to the Village. Fragile farmers return early.
    """

    EAT_THRESHOLD = 2           # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3      # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1     # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    ARMY_SIZE_FOR_FARMERS = 3   # farmers join the attack once this many warriors exist
    FARMER_MIN_HP_FOR_CAVE = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decision = [None] * n
        wheat = environment.farm.wheat

        # 1) Feed the most urgent villagers first, only while wheat lasts.
        eat_candidates = [i for i in range(n)
                          if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        eat_candidates.sort(key=lambda i: components[i].steps_since_meal, reverse=True)
        for i in eat_candidates:
            if wheat >= 1:
                decision[i] = "eat"
                wheat -= 1

        # Wheat needed for meals next step: villagers who will not have eaten recently.
        soon_needing_food = sum(1 for i in range(n)
                                if components[i].steps_since_meal >= 1)

        # 2) Spawn as many warriors as wheat allows, keeping a reserve for next step's meals.
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        while (len(free_farmers) >= 2
               and wheat - self.WARRIOR_SPAWN_WHEAT >= soon_needing_food):
            a, b = free_farmers.pop(0), free_farmers.pop(0)
            decision[a] = "spawn warrior"
            decision[b] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Fed warriors go to the Cave.
        for i in range(n):
            if (decision[i] is None
                    and components[i].role == "Warrior"
                    and components[i].steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 4) Fed healthy farmers join the attack once the army is big enough
        # and wheat still covers next step's meals.
        warriors_total = sum(1 for c in components if c.role == "Warrior")
        if warriors_total >= self.ARMY_SIZE_FOR_FARMERS:
            for i in range(n):
                c = components[i]
                if (decision[i] is None
                        and c.role == "Farmer"
                        and wheat >= soon_needing_food
                        and c.hp >= self.FARMER_MIN_HP_FOR_CAVE
                        and c.steps_since_meal <= self.WARRIOR_READY_STEPS):
                    decision[i] = "cave"

        # 5) Everyone else works the farm.
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Retreat before the starvation window closes.
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                environment.assign_group(c, "village")
            # Fragile farmers retreat so the Dragon's area attack cannot kill them.
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```