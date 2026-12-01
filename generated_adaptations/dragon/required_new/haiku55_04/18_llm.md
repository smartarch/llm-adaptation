## Revised strategy: revert to the warrior-only design that gave the best win rate

The last two versions both had a 0% win rate. In the most recent one, the spawn guard `len(farmers_in_village) - 2 >= 1` blocked nearly every spawn, which kept the warrior count low. The farmer-attack rule also reduced the damage output. The Dragon survived every game.

This version goes back to the simpler design that performed best in the simulator (33% win rate):

1. **Spawn whenever the budget allows.** Two fed villagers, preferring farmers, spawn one warrior when the wheat left after this step's meals covers 12 wheat plus the reserve for villagers who need food next step. The earlier farmer-count guard is removed because it blocked spawning.
2. **Only warriors attack.** Farmers never enter the Cave, so wheat production continues.
3. **Warriors fight while fed.** A fed warrior (`steps_since_meal <= 1`) goes to the Cave. In the Cave, it attacks while `steps_since_meal < 4` and returns to the Village otherwise. Returning warriors eat on arrival, so no villager reaches the 6-step starvation limit.
4. **Meals are budgeted.** Meals are limited by available wheat, the most-starved villagers eat first, and every component is assigned exactly once.

I can't run the simulator here, so I can't confirm the win rate. This version restores the design that previously won games, and it removes the rules that caused the 0% results.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers never
    attack; they produce the wheat for meals and for spawning new warriors.
    Spawning happens whenever the wheat left over covers the next step's meals.
    """

    EAT_THRESHOLD = 2        # village villagers eat when steps_since_meal >= this
    CAVE_RETURN_AT = 4       # cave warriors go home when steps_since_meal >= this
    CAVE_FED_LIMIT = 1       # village warriors may leave for cave when steps_since_meal <= this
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
        spare = wheat_after_meals - (village_due + cave_due) * self.MEAL_COST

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