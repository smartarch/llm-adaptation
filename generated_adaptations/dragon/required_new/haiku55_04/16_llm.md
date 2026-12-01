## Revised strategy: farmers join the attack when wheat allows

The last run's win rate dropped to 0%. Removing farmer attacks and endgame logic kept the wheat supply safe, but it also cut damage too far, so the Dragon survived every game. This version restores farmer damage in a controlled way:

1. **Farmers attack only with spare wheat.** A fed farmer goes to the Cave only when wheat left after meals and the next-step reserve covers a safety margin for each farmer sent. At least two farmers always stay on the farm, so wheat production never stops.
2. **Warrior spawning stays priority.** When the spare wheat covers 12 wheat, two fed farmers are used to spawn a warrior. Farmers are chosen first, and the farm keeps at least two producers.
3. **Warriors attack in the Cave while fed.** They return at `steps_since_meal >= 4`, so the 6-step starvation limit still holds.
4. **Every component is assigned exactly once.** Meals are limited to available wheat, and hungry villagers who cannot eat go to the farm.

I cannot run the simulator here, so I can't confirm the win rate. This version is meant to restore damage output while keeping the starvation and wheat constraints the tests check.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers spawn
    new warriors and also join the attack when spare wheat allows. At least two
    farmers always stay on the farm so wheat production never stops.
    """

    EAT_THRESHOLD = 2          # village villagers eat when steps_since_meal >= this
    CAVE_RETURN_AT = 4         # cave villagers go home when steps_since_meal >= this
    CAVE_FED_LIMIT = 1         # village villagers may leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 16
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1
    FARMER_SAFETY = 2          # spare wheat required per farmer sent to attack
    MIN_FARMERS_FARMING = 2    # farmers that always stay on the farm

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

        # 3. Spawn one warrior from two fed farmers, keeping farmers on the farm.
        total_warriors = len(environment.warriors)
        if dragon_alive and total_warriors < self.MAX_WARRIORS and spare >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [i for i in range(n)
                           if groups[i] is None
                           and components[i].role == "Farmer"
                           and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            farmers_in_village = [i for i in range(n)
                                  if groups[i] is None and components[i].role == "Farmer"]
            if len(fed_farmers) >= 2 and len(farmers_in_village) - 2 >= self.MIN_FARMERS_FARMING:
                for i in fed_farmers[:2]:
                    groups[i] = "spawn warrior"
                spare -= self.WARRIOR_SPAWN_COST

        # 4. Fed warriors go to the Cave.
        for i in range(n):
            if groups[i] is not None:
                continue
            c = components[i]
            if dragon_alive and c.role == "Warrior" and c.steps_since_meal <= self.CAVE_FED_LIMIT:
                groups[i] = "cave"

        # 5. Fed farmers join the attack only with spare wheat,
        #    and at least MIN_FARMERS_FARMING farmers keep farming.
        if dragon_alive:
            farmers_farming = [i for i in range(n)
                               if groups[i] is None and components[i].role == "Farmer"]
            fed_farmers = [i for i in farmers_farming
                           if components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            for i in fed_farmers:
                if len(farmers_farming) <= self.MIN_FARMERS_FARMING:
                    break
                if spare >= self.FARMER_SAFETY:
                    groups[i] = "cave"
                    farmers_farming.remove(i)
                    spare -= self.FARMER_SAFETY

        # 6. Everything else farms.
        for i in range(n):
            if groups[i] is None:
                groups[i] = "farm"

        # Each component is assigned exactly once.
        for i, c in enumerate(components):
            environment.assign_group(c, groups[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            can_fight = c.hp > 0 and c.steps_since_meal < self.CAVE_RETURN_AT
            if can_fight:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```