## Improvements

To kill the Dragon faster I make the economy more aggressive:
1. **More attackers:** Farmers join the attack as soon as wheat covers spawning + a food reserve (not only at 25+), since extra damage per step shortens the game more than extra wheat matters.
2. **Aggressive spawning:** Spawn warrior pairs whenever wheat allows, not just once — multiple pairs compound damage. Keep farmers spawning when the population is small.
3. **Tighter reserve:** Reserve only needs to cover villagers currently in the village (they're the ones eating now), freeing wheat for spawning/attacking sooner.
4. **Dragon finisher:** rush threshold raised to 25 HP so the final blow lands earlier.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            if v.steps_since_meal >= 3:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step: int):
        total = len(environment.farmers) + len(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        village_villagers = [v for v in environment.farmers if v.location == "Village"] + \
                            [v for v in environment.warriors if v.location == "Village"]
        reserve = len(village_villagers)  # one meal reserve per villager here

        assignments = {}

        # 1. Eating (top priority)
        for v in components:
            if v.steps_since_meal >= 4:
                if wheat > 0:
                    assignments[v] = "eat"
                    wheat -= 1
                else:
                    assignments[v] = "farm"
            elif v.steps_since_meal == 3 and wheat > 0:
                assignments[v] = "eat"
                wheat -= 1

        remaining = [v for v in components if v not in assignments]

        # 2. Spawning: aggressive, multiple pairs if possible
        no_warriors = len(environment.warriors) == 0
        while len(remaining) >= 2:
            if no_warriors or wheat >= 12 + reserve:
                if wheat >= 12:
                    assignments[remaining[0]] = "spawn warrior"
                    assignments[remaining[1]] = "spawn warrior"
                    wheat -= 12
                    remaining = remaining[2:]
                    no_warriors = False
                    continue
            if total < 5 and wheat >= 10 + reserve:
                farmers_left = [v for v in remaining if v.role == "Farmer"]
                if len(farmers_left) >= 2:
                    assignments[farmers_left[0]] = "spawn farmer"
                    assignments[farmers_left[1]] = "spawn farmer"
                    wheat -= 10
                    remaining = [v for v in remaining
                                 if v not in (farmers_left[0], farmers_left[1])]
                    continue
            break

        # 3. Combat vs farming
        if dragon_hp <= 25:
            for v in remaining:
                assignments[v] = "cave"
        else:
            for v in remaining:
                if v.role == "Warrior":
                    assignments[v] = "cave"
                elif wheat >= 12 + reserve and v.steps_since_meal <= 2:
                    # enough of an economy: farmers attack too
                    assignments[v] = "cave"
                else:
                    assignments[v] = "farm"

        for v, g in assignments.items():
            environment.assign_group(v, g)
```