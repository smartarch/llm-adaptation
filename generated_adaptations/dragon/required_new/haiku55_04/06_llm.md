## Revised strategy: longer cave shifts and earlier spawning

The last test run shows the game still ends with the Dragon alive, and the win rate is 33%. The steps are no longer violating constraints, so the remaining problem is speed. The Dragon needs about 34 warrior attacks, and the current plan gives too little damage per step. Three changes address this:

1. **Longer cave shifts.** Warriors now stay in the Cave while `steps_since_meal < 4` instead of `< 3`, so they attack one step longer per trip. They still return in time to eat before the 6-step starvation limit. The village eat threshold is unchanged at 2, so hungry warriors are still fed promptly.

2. **Earlier and more frequent spawning.** The spawn reserve now counts only villagers who will need a meal next step, not every villager who has eaten recently. This lets wheat go to new warriors sooner. The warrior cap rises from 10 to 16, which is still far above what a 30-step game typically needs.

3. **Fed warriors go to the Cave as soon as they are eligible.** The Cave-entry rule is unchanged: warriors with `steps_since_meal <= 1` leave for the Cave. Because warriors are added earlier, more of them attack together, so the Dragon's regeneration is blocked for more steps.

Assignments still cover every component exactly once, and the meal budget still uses only available wheat, so the earlier validity and assignment fixes stay in place.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers farm the
    wheat that funds meals and new warriors. Meals are limited by the wheat
    actually available, and spawning keeps a reserve only for villagers who
    will need food on the next step.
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

        # Villagers who will be hungry next step and need a reserved meal.
        due_next = sum(
            1 for i in range(n)
            if groups[i] is None and components[i].steps_since_meal >= 1
        )

        # 2. Optionally spawn one warrior from two fed villagers (prefer farmers).
        total_warriors = len(environment.warriors)
        if (dragon_alive and total_warriors < self.MAX_WARRIORS
                and wheat_after_meals - self.WARRIOR_SPAWN_COST >= due_next * self.MEAL_COST):
            fed_idx = [i for i in range(n)
                       if groups[i] is None and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            fed_farmers = [i for i in fed_idx if components[i].role == "Farmer"]
            fed_warriors = [i for i in fed_idx if components[i].role == "Warrior"]
            candidates = fed_farmers + fed_warriors
            if len(candidates) >= 2:
                for i in candidates[:2]:
                    groups[i] = "spawn warrior"

        # 3. Remaining fed warriors fight; everyone else farms.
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