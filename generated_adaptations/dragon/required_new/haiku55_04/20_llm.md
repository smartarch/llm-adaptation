## Revised strategy: count this step's farm income in the spawn budget

The remaining failures are at the end of the game: the Dragon is still alive at step 30. The run keeps warriors attacking and avoids starvation, so the bottleneck is how fast the warrior count grows.

The spawn check counts only wheat already in the granary. The test messages say that wheat left after a step also includes that step's farming. The spawn check ignores the 5 wheat each farming farmer produces this step, so it blocks spawns that the budget would allow.

**Changes:**

1. **Farm income counts toward spawning.** Each farmer that will farm this step adds 5 wheat to the spare budget, so a warrior can be spawned one step earlier.
2. **Reserve logic is unchanged.** Wheat is still held back for meals due next step, in the Village and in the Cave, so starvation checks should not regress.
3. **Assignment and cave rules are unchanged.** Every component is assigned exactly once, and warriors attack while `steps_since_meal < 4`.

I can't run the simulator or the tests here, so these results are not verified. The change is small and targeted at the damage bottleneck.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers produce
    the wheat for meals and for spawning new warriors. The spawn budget includes
    the wheat that farmers will produce during this step, while still reserving
    wheat for every villager that needs food next step.
    """

    EAT_THRESHOLD = 2        # village villagers eat when steps_since_meal >= this
    CAVE_RETURN_AT = 4       # cave warriors go home when steps_since_meal >= this
    CAVE_FED_LIMIT = 1       # village warriors may leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 16
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1
    FARM_OUTPUT = 5          # wheat produced per farmer per step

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

        # Hungry villagers who cannot eat stay on the farm.
        for i in hungry[can_eat:]:
            groups[i] = "farm"

        # 2. Reserve wheat for everyone who will need food next step (Village and Cave).
        village_due = sum(
            1 for i in range(n)
            if groups[i] is None and components[i].steps_since_meal >= 1
        )
        cave_due = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 1
        )
        reserve = (village_due + cave_due) * self.MEAL_COST

        # Farmers not eating this step will produce wheat during this step.
        farmers_idle = sum(
            1 for i in range(n)
            if groups[i] is None and components[i].role == "Farmer"
        )
        income = farmers_idle * self.FARM_OUTPUT
        spare = wheat_after_meals + income - reserve

        # 3. Spawn one warrior from two fed villagers (farmers preferred).
        total_warriors = len(environment.warriors)
        if dragon_alive and total_warriors < self.MAX_WARRIORS and spare >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [i for i in range(n)
                           if groups[i] is None
                           and components[i].role == "Farmer"
                           and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            fed_warriors = [i for i in range(n)
                            if groups[i] is None
                            and components[i].role == "Warrior"
                            and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            candidates = fed_farmers + fed_warriors
            if len(candidates) >= 2:
                for i in candidates[:2]:
                    groups[i] = "spawn warrior"

        # 4. Fed warriors fight in the Cave; everyone else farms.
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
            can_fight = c.hp > 0 and c.steps_since_meal < self.CAVE_RETURN_AT
            if c.role == "Warrior" and can_fight:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```