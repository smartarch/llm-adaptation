## Revised strategy: wheat-budgeted meals, index-based assignment

The failures came from three problems:

1. **Meals without wheat.** The village assigned more "eat" villagers than the farm had wheat for. The environment rejects these, so those villagers were left unassigned and starved.
2. **Unassigned villagers.** The `id()`-based bookkeeping was fragile. Each component is now tracked by its list index and assigned exactly once.
3. **Wheat reserve.** Spawning consumed wheat that was needed for the next round of meals. Spawning now only happens when wheat covers the spawn cost plus the meals expected next step.

**Changes:**

- **Meal budget:** Only as many hungry villagers eat as the current wheat allows, and the most starved eat first. Any hungry villager who cannot eat is still assigned to "farm" so the assignment is complete.
- **Spawn gate:** A warrior is spawned only if wheat remaining after this step's meals covers 12 wheat plus a reserve for the villagers who will need food soon. Farmers are preferred as the spawn pair, so warriors keep fighting.
- **Cave fighting:** Warriors attack while they have eaten within the last 2 steps, and return to the Village at 3. Farmers never enter the Cave.
- **Faster kill:** Warriors are spawned whenever the budget allows, up to a cap, so the damage rate grows early. The Dragon's regeneration is blocked because a warrior attacks each step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while fed. Farmers farm the wheat that funds meals
    and new warriors. Meals are limited by the wheat actually available, and
    spawning keeps a wheat reserve for the next round of meals.
    """

    EAT_THRESHOLD = 2        # village villagers eat when steps_since_meal >= this
    RETURN_THRESHOLD = 3     # cave warriors return when steps_since_meal >= this
    CAVE_FED_LIMIT = 1       # village warriors leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 10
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

        # Villagers who will need food soon (not yet eating, steps >= 1).
        due_soon = sum(
            1 for i in range(n)
            if groups[i] is None and components[i].steps_since_meal >= 1
        )

        # 2. Optionally spawn one warrior from two fed villagers.
        total_warriors = len(environment.warriors)
        spawn_pair = []
        if (dragon_alive and total_warriors < self.MAX_WARRIORS
                and wheat_after_meals - self.WARRIOR_SPAWN_COST >= due_soon * self.MEAL_COST):
            fed_idx = [i for i in range(n)
                       if groups[i] is None and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            # Prefer farmers as spawn inputs so warriors keep fighting.
            fed_farmers = [i for i in fed_idx if components[i].role == "Farmer"]
            fed_warriors = [i for i in fed_idx if components[i].role == "Warrior"]
            candidates = fed_farmers + fed_warriors
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]
                for i in spawn_pair:
                    groups[i] = "spawn warrior"

        # 3. Remaining fed villagers: fed warriors fight, everyone else farms.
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
            if c.role == "Warrior" and c.steps_since_meal < self.RETURN_THRESHOLD and c.hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```