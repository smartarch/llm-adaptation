## Diagnosis

The aggressive changes backfired: with everyone (including farmers) in the Cave, the Dragon's counterattacks (1 damage to everyone, eating a villager) can wipe out the population, and the wheat economy collapses so villagers starve or can't respawn. Win rate dropped from 100% to 33%.

## Revised strategy

Revert to the proven stable approach (farmers keep farming, one spawn pair at a time), with only modest speedups:
- Reserve covers all villagers (not just those in the village) for safety.
- Farmers join the attack at a higher wheat threshold (25), keeping the economy safe.
- Multiple spawn pairs only when wheat is very abundant (≥ 12 + reserve per extra pair).
- Rush threshold back at 20 HP so it triggers only when the kill is genuinely near.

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

        # 2. Spawning: one pair per step, more only when wheat is abundant
        no_warriors = len(environment.warriors) == 0
        max_pairs = 1 + max(0, (wheat - reserve) // 24)
        pairs = 0
        while pairs < max_pairs and len(remaining) >= 2:
            if wheat >= 12:
                assignments[remaining[0]] = "spawn warrior"
                assignments[remaining[1]] = "spawn warrior"
                wheat -= 12
                remaining = remaining[2:]
                pairs += 1
            elif total < 5 and wheat >= 10:
                farmers_left = [v for v in remaining if v.role == "Farmer"]
                if len(farmers_left) >= 2:
                    assignments[farmers_left[0]] = "spawn farmer"
                    assignments[farmers_left[1]] = "spawn farmer"
                    wheat -= 10
                    remaining = [v for v in remaining
                                 if v not in (farmers_left[0], farmers_left[1])]
                    pairs += 1
                else:
                    break
            else:
                break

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