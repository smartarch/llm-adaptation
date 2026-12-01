More aggression backfired — warriors went to the cave too hungry and the raid fizzled. The fix is smarter scheduling: a warrior should travel to the cave **right after eating** (meal counter near 0) so it gets the maximum number of attack steps per cycle, and return just before it must eat again. I also keep the economy buffer larger and spawn warriors steadily, and I make sure some warriors stay behind as insurance against the Dragon eating everyone.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # leave at the last safe moment: arrive home hungry, then eat
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)

        # 1) feeding: hungriest first, limited by available wheat
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= 3),
            key=lambda c: -c.steps_since_meal,
        )
        eat_ids = set(id(c) for c in hungry[:max(0, wheat)])
        remaining_wheat = wheat - len(eat_ids)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2) spawning: build warriors steadily whenever affordable
        spawn_ids = []
        if step >= 2 and remaining_wheat >= 12 + n_all and len(idle) >= 2:
            candidates = sorted(idle, key=lambda c: 0 if c.role == "Farmer" else 1)
            spawn_ids = [id(candidates[0]), id(candidates[1])]
            remaining_wheat -= 12
            idle = idle[2:]
            # with a big surplus also grow the economy
            if step >= 6 and remaining_wheat >= 22 + n_all and len(idle) >= 2:
                candidates = sorted(idle, key=lambda c: 1 if c.role == "Warrior" else 0)
                spawn_ids += [id(candidates[0]), id(candidates[1])]
                remaining_wheat -= 10
                idle = idle[2:]

        # 3) warriors raid right after eating (max attack time per food cycle);
        #    keep at least one warrior at home as insurance
        economy_ok = remaining_wheat >= 2 * n_all
        warriors_idle = [c for c in idle if c.role == "Warrior"]
        n_raiders = len([w for w in environment.warriors if w.location == "Cave"]) \
            + max(0, len(warriors_idle) - 1)

        for c in components:
            if id(c) in eat_ids:
                environment.assign_group(c, "eat")
            elif id(c) in spawn_ids:
                environment.assign_group(c, "spawn warrior")
            elif (c.role == "Warrior" and economy_ok
                  and c.steps_since_meal <= 1
                  and n_raiders > 0):
                if c in warriors_idle:
                    n_raiders -= 1
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
```