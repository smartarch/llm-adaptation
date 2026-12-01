## Diagnosis

Two bugs caused the failures:
1. I passed group **indices** to `assign_group` instead of group **names** — the environment expects the exact group name string.
2. Villagers were never reliably eating (starvation at step 7), and cave villagers were pulled home too late (steps_since_meal ≥ 5 is too late — by the time they get home and eat, 6 steps have passed).

## Revised strategy

- **Cave:** any villager with `steps_since_meal >= 3` heads home (so they can eat in time); everyone else attacks.
- **Village:** eat at `steps_since_meal >= 4` (if wheat available; otherwise farm to produce wheat). Warriors go attack. Farmers farm, but if wheat is plentiful they go help attack. Villagers are pulled into "spawn warrior" pairs whenever wheat covers spawning plus a food reserve — this is essential since one warrior alone (3 dmg/attack with travel overhead) cannot kill 100 HP in 30 steps. If no warriors exist, spawning warriors takes absolute priority; with few villagers and spare wheat, farmers spawn more farmers.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            if v.steps_since_meal >= 3:
                # head home now so we can eat before hitting 6 steps
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step: int):
        farmers = [f for f in environment.farmers if f.location == "Village"]
        warriors = [w for w in environment.warriors if w.location == "Village"]
        total = len(environment.farmers) + len(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assignments = {}

        # 1. Eating decisions (top priority)
        for v in components:
            if v.steps_since_meal >= 4:
                if wheat > 0:
                    assignments[v] = "eat"
                    wheat -= 1
                else:
                    # no food: farm to produce wheat (must eat asap next step)
                    assignments[v] = "farm"
            elif v.steps_since_meal == 3 and wheat > 0:
                # eat early while we can afford it, safety buffer
                assignments[v] = "eat"
                wheat -= 1

        remaining = [v for v in components if v not in assignments]
        reserve = total  # keep one meal in reserve per villager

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
            # prefer farmers as spawn fodder when possible (warriors better attacking)
            candidates = sorted(remaining, key=lambda v: 0 if v.role == "Farmer" else 1)
            for v in candidates[:2]:
                assignments[v] = spawn_group
            remaining = [v for v in remaining if v not in assignments]
            wheat -= 10 if spawn_group == "spawn farmer" else 12

        # 3. Combat: near-death dragon -> everyone rushes
        if dragon_hp <= 20:
            for v in remaining:
                assignments[v] = "cave"
        else:
            # warriors attack
            for v in remaining:
                if v.role == "Warrior":
                    assignments[v] = "cave"
            # farmers: farm, but help attack when wheat is plentiful
            for v in remaining:
                if v not in assignments:
                    if wheat >= 25 and v.steps_since_meal <= 2:
                        assignments[v] = "cave"
                    else:
                        assignments[v] = "farm"

        for v, g in assignments.items():
            environment.assign_group(v, g)
```