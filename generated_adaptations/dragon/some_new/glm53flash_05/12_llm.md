## Diagnosis

The stricter spawning condition (`wheat >= 12 + reserve`) blocks warrior spawning most of the time, so the attack force grows too slowly and the Dragon outpaces us — win rate dropped to 67%. The best-performing version was the earlier one (100% win rate, 24.3 steps), which spawned whenever wheat covered the cost plus reserve but **only counted villagers currently in the village** for the reserve, and used `>= 12` unconditionally when no warriors existed. I'm reverting to that proven logic, keeping the safer economy elsewhere.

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
        reserve = len(village_villagers)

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

        # 2. Spawning: at most one pair per step
        no_warriors = len(environment.warriors) == 0
        if len(remaining) >= 2:
            if (no_warriors and wheat >= 12) or wheat >= 12 + reserve:
                assignments[remaining[0]] = "spawn warrior"
                assignments[remaining[1]] = "spawn warrior"
                remaining = remaining[2:]
            elif total < 5 and wheat >= 10 + reserve:
                farmers_left = [v for v in remaining if v.role == "Farmer"]
                if len(farmers_left) >= 2:
                    assignments[farmers_left[0]] = "spawn farmer"
                    assignments[farmers_left[1]] = "spawn farmer"
                    remaining = [v for v in remaining
                                 if v not in (farmers_left[0], farmers_left[1])]

        # 3. Combat vs farming
        if dragon_hp <= 20:
            for v in remaining:
                assignments[v] = "cave"
        else:
            for v in remaining:
                if v.role == "Warrior":
                    assignments[v] = "cave"
                elif wheat >= 25 and v.steps_since_meal <= 2:
                    assignments[v] = "cave"
                else:
                    assignments[v] = "farm"

        for v, g in assignments.items():
            environment.assign_group(v, g)
```