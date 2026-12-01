## Diagnosis

The starvation and cave-timing violations are gone, so the strategy is now safe. It still never kills the Dragon within 30 steps, which is the real problem:

1. **Too few attackers.** A villager has to return to the Village to eat at least every few steps. A warrior therefore attacks only briefly per trip, and the Dragon's 100 HP plus 5 HP/step regeneration outpaces the damage.
2. **Army growth is too slow.** Warriors are spawned only when the wheat reserve allows it, and the spawn rate is capped at one pair per step. Each new warrior adds 3 damage per step, so a larger army early matters most.
3. **Wheat is underused.** Farmers produce 5 wheat per step, but the reserve rule keeps much of it idle. Surplus wheat should go into more warriors.

## Revised strategy

- **Village, spawning:** spawn a warrior whenever two farmers are free and wheat covers the 12-wheat cost plus meals due in the next step. The reserve is reduced to the minimum needed to keep everyone fed, so warriors are produced at the fastest rate the economy allows.
- **Village, cave dispatch:** all fed warriors (`steps_since_meal <= 1`) go to the Cave. When wheat is in surplus (at least 25), fed farmers also attack, since they add 1 damage each and their wheat is no longer needed.
- **Cave:** the retreat threshold stays at 2 so the starvation and cave-timing constraints are never broken. Fragile farmers still retreat at `hp <= 1`.
- **Feeding:** unchanged. Villagers at 2 steps without food eat first, most urgent first, while wheat lasts.

The result is a larger attacking force that keeps the constraints intact. The win is not guaranteed within 30 steps, but this is the fastest route the constraints allow.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Aggressive warrior build-up with strict starvation safety.

    Village: feed villagers at 2 steps without food (most urgent first, only
    while wheat lasts). Spawn warriors as soon as wheat covers the cost plus
    the meals due next step. Send fed warriors to the Cave, and fed farmers
    too when wheat is in surplus.

    Cave: attack, retreat at 2 steps without food so the walk home and the
    meal finish before the starvation limit. Fragile farmers retreat too.
    """

    EAT_THRESHOLD = 2           # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 2      # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1     # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SURPLUS_WHEAT = 25   # farmers join the attack only with this much wheat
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

        # 2) Spawn a warrior as soon as wheat covers the cost plus meals due next step.
        # Villagers with steps_since_meal >= 1 will need food soon.
        soon_needing_food = sum(1 for i in range(n)
                                if components[i].steps_since_meal >= 1)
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

        # 4) Fed farmers join the attack when wheat is in surplus.
        for i in range(n):
            c = components[i]
            if (decision[i] is None
                    and c.role == "Farmer"
                    and wheat >= self.FARMER_SURPLUS_WHEAT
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