## Diagnosis

Only the `initial_wheat=15,seed=1` scenario fails — there, the aggressive multi-pair spawning drains wheat too fast (12 wheat per pair while only farmers produce), so the population starves or the Dragon regenerates faster than we damage it. The fix: spawn at most **one pair per step**, and only when wheat comfortably covers the spawn cost **plus a reserve** (as in the earlier stable 24.3-step version). This keeps the economy sustainable while still growing the attack force steadily.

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
        reserve = total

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

        # 2. Spawning: at most one pair per step, only if affordable with reserve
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