Seed 3 likely runs out of damage: the Dragon eats a warrior or regen outpaces the small wave, and the game drags past 30 steps. Two improvements: (1) spawn Warriors more often (warrior-biased alternation, cap raised to 6), and (2) in the endgame — when the Dragon is close to death and time is short — also send healthy Farmers to the Cave (1 damage each still helps finish it before the deadline):

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.spawn_toggle = 0

    def assign_in_village(self, components, environment, group_ids, step):
        assigned = set()

        def put(c, group):
            if c not in assigned:
                assigned.add(c)
                environment.assign_group(c, group)

        wheat = environment.farm.wheat
        dragon = environment.dragon
        all_villagers = list(environment.warriors) + list(environment.farmers)
        total_warriors = len(environment.warriors)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Endgame check: if the Dragon is close to death and few warriors
        # are attacking, send farmers too so the kill lands before step 30.
        steps_left = 30 - step
        potential_dmg = (warriors_in_cave + 2) * 3 * max(steps_left - 2, 0)
        desperate = dragon.hp > potential_dmg and steps_left <= 12

        # 1. Hungry villagers eat first (leave slack before starving at 6).
        for c in components:
            if c.steps_since_meal >= 4 and wheat >= 1:
                put(c, "eat")
                wheat -= 1

        # 2. Send healthy villagers to the Cave (continuous damage).
        for c in components:
            if c in assigned:
                continue
            if c.role == "Warrior" and c.hp >= 2 and c.steps_since_meal <= 3:
                put(c, "cave")
            elif (desperate and c.hp >= 4 and c.steps_since_meal <= 2
                  and warriors_in_cave + step * 0 >= 0):
                put(c, "cave")

        # 3. Spawn new villagers from surplus wheat.
        #    Warrior-biased alternation keeps the army growing while
        #    still adding farmers for the wheat economy.
        reserve = 0
        for v in all_villagers:
            if v.steps_since_meal >= 3:
                reserve += 1
            elif v.steps_since_meal >= 2 and v.location == "Cave":
                reserve += 1

        total_villagers = len(all_villagers)
        free = [c for c in components
                if c not in assigned and c.steps_since_meal < 4]
        while len(free) >= 2:
            if total_warriors < 3:
                want_warrior = True
            elif total_warriors < 6 and self.spawn_toggle % 3 != 2:
                want_warrior = True
            else:
                want_warrior = total_villagers < 6
            cost = 12 if want_warrior else 10
            if wheat - cost < reserve:
                break
            pair = free[:2]
            free = free[2:]
            wheat -= cost
            group = "spawn warrior" if want_warrior else "spawn farmer"
            for c in pair:
                put(c, group)
            self.spawn_toggle += 1

        # 4. Everyone else farms.
        for c in components:
            put(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes one step: leave at ssm == 4 so they can eat
            # before starving (6 steps without food).
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```