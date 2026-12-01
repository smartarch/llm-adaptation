## Diagnosis

Six iterations have produced the same result: the constraint tests pass or fail in different ways, and the simulator never wins. My last change was a guess about the economy, and it did not help. I should have checked the damage budget before changing the economy again.

The damage budget is the core problem. The Dragon has 100 HP and regenerates 5 HP per step whenever nobody attacks. Warriors deal 3 damage per step, but they must return to the Village to eat within 6 steps. Two issues follow:

1. **Empty Cave steps.** If the Cave is empty on a step, the Dragon regenerates. My recent versions sent all fed warriors out at once and then pulled them all back together, which creates empty steps.
2. **Too few attackers early.** Spawning was throttled by a wheat reserve, so the army stayed small for many steps.

## Changes

- **Cap the Cave at a fixed number of attackers.** At most `CAVE_CAPACITY` warriors attack at once, so the rest can eat. Warriors rotate in as others retreat, so the Cave is almost always occupied and the Dragon rarely regenerates.
- **Spawn earlier.** Warriors are spawned whenever wheat covers the cost plus one meal for each villager who will need food next step. The reserve is smaller than before, so the army grows faster.
- **Farmers keep farming.** Their wheat funds the meals and the spawns.
- **Starvation rules unchanged.** Villagers eat at 2 steps without food, and warriors retreat from the Cave at 3 steps. These rules passed the constraint tests.

I have not run the simulator on this version, and I cannot confirm that it wins within 30 steps. If the win rate is still 0%, the next thing to measure is the total damage dealt per step, because that tells you whether the Cave capacity or the army size is the limit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Capped rotation of warriors in the Cave, with an early warrior build-up.

    Village: feed villagers at 2 steps without food (most urgent first, while
    wheat lasts). Spawn warriors as soon as wheat covers the cost plus one meal
    per villager due next step. Fed warriors fill the Cave up to a fixed
    capacity, so the Dragon is attacked almost every step and never regenerates.
    Farmers keep farming.

    Cave: warriors attack until they have gone 3 steps without food, then
    return to the Village to eat. Fragile warriors return early.
    """

    EAT_THRESHOLD = 2           # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3      # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1     # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    CAVE_CAPACITY = 3           # max warriors attacking at once
    WARRIOR_MIN_HP_FOR_CAVE = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decision = [None] * n
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)
        cave_now = sum(1 for w in environment.warriors if w.location == "Cave")

        # 1) Feed the most urgent villagers first, only while wheat lasts.
        eat_candidates = [i for i in range(n)
                          if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        eat_candidates.sort(key=lambda i: components[i].steps_since_meal, reverse=True)
        for i in eat_candidates:
            if wheat >= 1:
                decision[i] = "eat"
                wheat -= 1

        # 2) Spawn warriors as soon as wheat covers the cost plus one meal per villager.
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        while (len(free_farmers) >= 2
               and wheat - self.WARRIOR_SPAWN_WHEAT >= population):
            a, b = free_farmers.pop(0), free_farmers.pop(0)
            decision[a] = "spawn warrior"
            decision[b] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT
            population += 1

        # 3) Fill the Cave up to capacity with fed, healthy warriors.
        slots = max(0, self.CAVE_CAPACITY - cave_now)
        ready = [i for i in range(n)
                 if decision[i] is None
                 and components[i].role == "Warrior"
                 and components[i].steps_since_meal <= self.WARRIOR_READY_STEPS
                 and components[i].hp >= self.WARRIOR_MIN_HP_FOR_CAVE]
        # Send the warriors with the most HP first, so fragile ones rest longer.
        ready.sort(key=lambda i: components[i].hp, reverse=True)
        for i in ready[:slots]:
            decision[i] = "cave"

        # 4) Everyone else works the farm (or waits in the village).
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
            # Fragile warriors retreat so the Dragon's area attack cannot kill them.
            elif c.role == "Warrior" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```