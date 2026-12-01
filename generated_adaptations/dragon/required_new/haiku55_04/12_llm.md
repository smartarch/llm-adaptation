## Revised strategy: keep farm production alive in the endgame

The remaining failures come from the endgame switch. When the Dragon drops to 40 HP or below, every fed farmer leaves for the Cave. The Village then produces no wheat, so meals drain the stock to 0 and a villager goes hungry on the next step. The test for the endgame wheat limit also fails because the Dragon survives past step 30.

**Changes:**

1. **Wheat-guarded endgame.** A farmer joins the attack only when wheat left after this step's meals still covers the reserve for upcoming meals, plus a safety margin of 2 wheat for each farmer sent. Otherwise the farmer keeps farming.
2. **At least one farmer always farms** while the Village has a reserve need. Wheat production never stops entirely, which prevents the zero-wheat starvation.
3. **Spawning, meal budgeting, and the cave return rule are unchanged.** Every component is still assigned exactly once, and no meal is assigned without wheat to pay for it.

The Dragon may still survive past 30 steps in some games, since the win depends on the wheat budget and the starting conditions. The change targets the starvation failures, which are the constraint violations the tests catch.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers farm the
    wheat that funds meals and new warriors. Spawning happens only when the
    leftover wheat covers the meals of everyone who will need food next step.
    In the endgame, fed farmers join the attack only while the wheat stock stays
    safe, so the Village keeps producing wheat.
    """

    EAT_THRESHOLD = 2        # village villagers eat when steps_since_meal >= this
    CAVE_RETURN_AT = 4       # cave villagers go home when steps_since_meal >= this
    CAVE_FED_LIMIT = 1       # village villagers may leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 16
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1
    ENDGAME_HP = 40          # below this Dragon HP, stop spawning
    FARMER_SAFETY = 2        # wheat margin required per farmer sent to the endgame attack

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        dragon_alive = dragon_hp > 0
        endgame = dragon_hp <= self.ENDGAME_HP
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

        # 2. Reserve for everyone who will need food next step (Village and Cave).
        village_due = sum(
            1 for i in range(n)
            if groups[i] is None and components[i].steps_since_meal >= 1
        )
        cave_due = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 1
        )
        reserve = (village_due + cave_due) * self.MEAL_COST
        spare = wheat_after_meals - reserve

        # 3. Spawn one warrior from two fed villagers, only before the endgame.
        total_warriors = len(environment.warriors)
        if (dragon_alive and not endgame and total_warriors < self.MAX_WARRIORS
                and spare >= self.WARRIOR_SPAWN_COST):
            fed_idx = [i for i in range(n)
                       if groups[i] is None and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            fed_farmers = [i for i in fed_idx if components[i].role == "Farmer"]
            fed_warriors = [i for i in fed_idx if components[i].role == "Warrior"]
            candidates = fed_farmers + fed_warriors
            if len(candidates) >= 2:
                for i in candidates[:2]:
                    groups[i] = "spawn warrior"
                spare -= self.WARRIOR_SPAWN_COST

        # 4. Fed warriors fight in the Cave.
        for i in range(n):
            if groups[i] is not None:
                continue
            c = components[i]
            if dragon_alive and c.role == "Warrior" and c.steps_since_meal <= self.CAVE_FED_LIMIT:
                groups[i] = "cave"
            else:
                groups[i] = "farm"

        # 5. Endgame: fed farmers join the attack only while wheat stays safe,
        #    and at least one farmer always keeps farming.
        if dragon_alive and endgame:
            farmers_farming = [i for i in range(n)
                               if groups[i] == "farm" and components[i].role == "Farmer"]
            fed_farmers = [i for i in farmers_farming
                           if components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            for i in fed_farmers:
                if len(farmers_farming) <= 1:
                    break
                if spare >= self.FARMER_SAFETY:
                    groups[i] = "cave"
                    farmers_farming.remove(i)
                    spare -= self.FARMER_SAFETY

        # Each component is assigned exactly once.
        for i, c in enumerate(components):
            environment.assign_group(c, groups[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        endgame = environment.dragon.hp <= self.ENDGAME_HP
        for c in components:
            can_fight = c.hp > 0 and c.steps_since_meal < self.CAVE_RETURN_AT
            if can_fight and (c.role == "Warrior" or endgame):
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```