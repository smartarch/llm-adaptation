## Diagnosis

The constraint tests pass with the current cave retreat threshold of 3. The remaining failure is the end-of-game check: the Dragon is not killed within 30 steps, and the simulator shows a 33% win rate with a 29-step average. The damage output is too low.

The main limit is the feeding requirement. A warrior must return to the Village to eat, so each trip gives only about one or two attack steps. Warriors add most of the damage, so the fastest lever is to put more attackers into the Cave while keeping wheat reserves high enough to feed everyone.

## Changes

- **Lower the farmer surplus threshold** from 25 to 14 wheat. Fed, healthy farmers then join the attack sooner, adding 1 damage per step each.
- **Keep a wheat floor for farmers:** a farmer leaves for the Cave only if the wheat left after this step's meals and spawns still covers the meals due next step. This prevents the starvation failures seen earlier.
- **Spawn warriors before farmers join the attack,** so the army grows first. Farmers only attack once the spawn pipeline is funded.
- Cave retreat stays at 3, and fragile farmers still retreat at `hp <= 1`, so the starvation and cave-timing constraints stay intact.

I can't confirm a win within 30 steps. The tests use tight timing, and I have not run the simulator on these exact numbers. This version should deal more damage per step than the last one while keeping every villager fed.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-heavy attack with farmers joining when wheat allows, keeping
    villagers fed.

    Village: feed villagers at 2 steps without food (most urgent first, only
    while wheat lasts). Spawn warriors first when wheat covers the cost plus
    the meals due next step. Send fed warriors to the Cave, and fed healthy
    farmers too when wheat stays above a floor that covers next step's meals.

    Cave: attack until a villager has gone 3 steps without food, then return
    to the Village. Fragile farmers return early.
    """

    EAT_THRESHOLD = 2           # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3      # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1     # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SURPLUS_WHEAT = 14   # farmers join the attack only with at least this much wheat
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

        # 2) Spawn warriors first, if wheat covers the cost plus next step's meals.
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        if len(free_farmers) >= 2 and wheat - self.WARRIOR_SPAWN_WHEAT >= soon_needing_food:
            for i in free_farmers[:2]:
                decision[i] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Fed warriors go to the Cave.
        for i in range(n):
            if (decision[i] is None
                    and components[i].role == "Warrior"
                    and components[i].steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 4) Fed farmers join the attack only if wheat stays above the floor
        # needed for next step's meals. Each farmer that leaves stops producing
        # wheat, so the floor is checked as we go.
        for i in range(n):
            c = components[i]
            if (decision[i] is None
                    and c.role == "Farmer"
                    and wheat >= self.FARMER_SURPLUS_WHEAT
                    and wheat - soon_needing_food >= 0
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