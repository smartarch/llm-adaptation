## Revised strategy: reserve wheat for villagers in the Cave too

The failing tests show wheat dropping to 0 while villagers still need a meal on the next step. The cause is that the reserve only counted villagers in the Village. Warriors in the Cave also become hungry, and they return to the Village needing food. Spawning could therefore take the last wheat that those villagers needed.

**Changes:**

1. **Full meal reserve:** The reserve now counts every villager who will need food next step, both in the Village and in the Cave (`steps_since_meal >= 1`). Spawning happens only if wheat left after this step's meals still covers 12 wheat plus that whole reserve.
2. **Consistent meal budget:** The meal logic is unchanged. It still feeds the most-starved villagers first, limited by available wheat.
3. **Assignment safety:** Every component is still assigned exactly once. Hungry villagers who cannot eat are sent to "farm", and the cave logic is unchanged.

The cave logic keeps warriors fighting while they are fed and returns them to the Village at 4 steps since their last meal, so the 6-step starvation limit is respected. The win rate may still be limited by the 30-step window, since the spawn reserve now delays some warriors. Fewer starvation failures should still raise the number of valid wins.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers farm the
    wheat that funds meals and new warriors. Spawning is allowed only when the
    wheat left over still covers the meals of every villager (Village and Cave)
    that will need food on the next step.
    """

    EAT_THRESHOLD = 2        # village villagers eat when steps_since_meal >= this
    CAVE_RETURN_AT = 4       # cave warriors go home when steps_since_meal >= this
    CAVE_FED_LIMIT = 1       # village warriors leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 16
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat
        n = len(components)
        groups = [None] * n

        # 1. Hungry villagers eat, most-starved first, limited by available wheat.
        hungry = [i for i in range(n) if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda i: -components[i].steps_since_meal)
        can_eat = min(len(hungry), max(0, int(wheat // self.MEAL_COST)))
        for i in hungry[:can_eat]:
            groups[i] = "eat"
        wheat_after_meals = wheat - can_eat * self.MEAL_COST

        # Hungry villagers who cannot eat stay on the farm (no wheat to spend).
        for i in hungry[can_eat:]:
            groups[i] = "farm"

        # 2. Reserve for everyone who will need food next step:
        #    - Village villagers not eating this step with steps_since_meal >= 1
        #    - Cave villagers (they return to the Village and will need food)
        village_due = sum(
            1 for i in range(n)
            if groups[i] is None and components[i].steps_since_meal >= 1
        )
        cave_due = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 1
        )
        reserve = (village_due + cave_due) * self.MEAL_COST

        # 3. Optionally spawn one warrior from two fed villagers (prefer farmers).
        total_warriors = len(environment.warriors)
        if (dragon_alive and total_warriors < self.MAX_WARRIORS
                and wheat_after_meals - self.WARRIOR_SPAWN_COST >= reserve):
            fed_idx = [i for i in range(n)
                       if groups[i] is None and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            fed_farmers = [i for i in fed_idx if components[i].role == "Farmer"]
            fed_warriors = [i for i in fed_idx if components[i].role == "Warrior"]
            candidates = fed_farmers + fed_warriors
            if len(candidates) >= 2:
                for i in candidates[:2]:
                    groups[i] = "spawn warrior"

        # 4. Remaining fed warriors fight; everyone else farms.
        for i in range(n):
            if groups[i] is not None:
                continue
            c = components[i]
            if dragon_alive and c.role == "Warrior" and c.steps_since_meal <= self.CAVE_FED_LIMIT:
                groups[i] = "cave"
            else:
                groups[i] = "farm"

        # Each component is assigned exactly once.
        for i, c in enumerate(components):
            environment.assign_group(c, groups[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if (c.role == "Warrior" and c.hp > 0
                    and c.steps_since_meal < self.CAVE_RETURN_AT):
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```