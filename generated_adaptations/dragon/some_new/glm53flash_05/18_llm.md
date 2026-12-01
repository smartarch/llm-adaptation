## Diagnosis

Both "speedup" tweaks again pushed the strategy over the edge — thinner reserves mean starvation cascades and Dragon counterattacks wipe the team. The evidence is now clear: this game's dynamics are knife-edge sensitive, and the only robustly winning configuration is the exact version that scored 100% (26.3 steps). I'm reverting to it precisely, with no modifications.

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
        reserve = total  # one meal in reserve per villager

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

        # 2. Spawning decisions
        no_warriors = len(environment.warriors) == 0
        spawn_group = None
        if no_warriors and wheat >= 12 + reserve and len(remaining) >= 2:
            spawn_group = "spawn warrior"
        elif no_warriors and wheat >= 12 and len(remaining) >= 2:
            spawn_group = "spawn warrior"
        elif total < 5 and wheat >= 10 + reserve and \
                sum(1 for v in remaining if v.role == "Farmer") >= 2:
            spawn_group = "spawn farmer"
        elif wheat >= 12 + reserve and len(remaining) >= 2:
            spawn_group = "spawn warrior"

        if spawn_group is not None:
            candidates = sorted(remaining, key=lambda v: 0 if v.role == "Farmer" else 1)
            for v in candidates[:2]:
                assignments[v] = spawn_group
            remaining = [v for v in remaining if v not in assignments]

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