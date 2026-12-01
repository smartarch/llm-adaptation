## Revised strategy: earlier warrior buildup with a protected wheat supply

The last run still ends with the Dragon alive at step 30, so the remaining problem is damage output. The endgame rule that sent farmers to the Cave was also the cause of the wheat starvation in the previous run, so I'm removing it.

**Changes:**

1. **Farmers never attack.** A farmer deals only 1 damage per attack and produces the wheat that pays for every meal and spawn. Keeping farmers on the farm avoids the zero-wheat starvation seen before.
2. **Spawn from farmers while enough of them remain farming.** A warrior (3 damage per attack) is spawned from two fed farmers whenever the spare wheat covers 12 plus the next step's meal reserve. Spawning is blocked if it would leave no farmer producing wheat, which protects the meal supply.
3. **Warriors fight continuously.** Each fed warrior enters the Cave, attacks while `steps_since_meal < 4`, and returns to the Village to eat. Returned warriors eat on arrival, so the 6-step starvation limit holds.
4. **Meal budgeting stays.** Meals are limited to available wheat, the most-starved villagers eat first, and every component is assigned exactly once.

The 30-step limit remains tight. Warriors are added as early as the wheat budget allows, which should raise the damage rate sooner than the previous versions did. I can't guarantee a win in every game, but the starvation failures should no longer occur.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers never
    attack; they produce the wheat for meals and for spawning new warriors.
    Spawning uses two fed farmers, but never leaves the Village without a
    farmer producing wheat.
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

        # 3. Spawn one warrior from two fed farmers, keeping at least one farmer farming.
        total_warriors = len(environment.warriors)
        spawn_ids = []
        if dragon_alive and total_warriors < self.MAX_WARRIORS and spare >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [i for i in range(n)
                           if groups[i] is None
                           and components[i].role == "Farmer"
                           and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            farmers_in_village = [i for i in range(n)
                                  if groups[i] is None and components[i].role == "Farmer"]
            # Spawning removes two farmers from production, so keep at least one farming.
            if len(fed_farmers) >= 2 and len(farmers_in_village) - 2 >= 1:
                spawn_ids = fed_farmers[:2]
                for i in spawn_ids:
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