## Revised strategy: endgame all-in attack

The remaining failures are not starvation errors. The Dragon is still alive when the game ends, so the run times out at 30 steps. Warrior spawning is slow because each new warrior uses 12 wheat and the wheat reserve for meals limits it. The Dragon also regenerates 5 HP per step whenever nobody attacks, which adds to the damage needed.

**Changes:**

1. **Endgame switch.** When the Dragon's HP drops to `ENDGAME_HP` (40) or below, the remaining fight is short enough that a new warrior would not pay off in time. Spawning stops, and every fed villager in the Village (farmers included) goes to the Cave to attack. Farmers add 1 damage per attack, which helps close the gap in the last few steps.
2. **Endgame cave rule.** In the Cave, any villager with `steps_since_meal < CAVE_RETURN_AT` and `hp > 0` attacks. Others return to the Village to eat. This keeps the starvation limit intact while maximizing damage.
3. **Unchanged safety logic.** Meal budgeting, the wheat reserve, and the rule that every component is assigned exactly once all stay in place. Before the endgame, the strategy behaves as before.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they have eaten recently. Farmers farm the
    wheat that funds meals and new warriors. Spawning is allowed only when the
    wheat left over covers the meals of every villager that will need food next
    step. When the Dragon is nearly dead, all fed villagers join the attack.
    """

    EAT_THRESHOLD = 2        # village villagers eat when steps_since_meal >= this
    CAVE_RETURN_AT = 4       # cave villagers go home when steps_since_meal >= this
    CAVE_FED_LIMIT = 1       # village villagers may leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 16
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1
    ENDGAME_HP = 40          # below this Dragon HP, stop spawning and send everyone fed to fight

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

        # Hungry villagers who cannot eat stay on the farm (no wheat to spend).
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

        # 3. Spawn one warrior from two fed farmers/warriors, only before the endgame.
        total_warriors = len(environment.warriors)
        if (dragon_alive and not endgame and total_warriors < self.MAX_WARRIORS
                and wheat_after_meals - self.WARRIOR_SPAWN_COST >= reserve):
            fed_idx = [i for i in range(n)
                       if groups[i] is None and components[i].steps_since_meal <= self.CAVE_FED_LIMIT]
            fed_farmers = [i for i in fed_idx if components[i].role == "Farmer"]
            fed_warriors = [i for i in fed_idx if components[i].role == "Warrior"]
            candidates = fed_farmers + fed_warriors
            if len(candidates) >= 2:
                for i in candidates[:2]:
                    groups[i] = "spawn warrior"

        # 4. Remaining fed villagers fight; everyone else farms.
        #    Endgame: all fed villagers join the attack, farmers included.
        for i in range(n):
            if groups[i] is not None:
                continue
            c = components[i]
            if dragon_alive and c.steps_since_meal <= self.CAVE_FED_LIMIT:
                if endgame or c.role == "Warrior":
                    groups[i] = "cave"
                else:
                    groups[i] = "farm"
            else:
                groups[i] = "farm"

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