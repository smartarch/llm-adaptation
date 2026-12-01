The raids are too slow because villagers spend too much time on food cycles. Key changes: villagers only eat when truly necessary (`steps_since_meal >= 5`, so a warrior gets ~4 full attack steps per cycle instead of 2), everyone eats as late as possible to conserve wheat, all warriors raid together as one big wave (burst damage beats trickling), and warrior spawning starts immediately.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # leave at 5: arrive in village at 6, eat immediately
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)

        # 1) feed only those about to starve (5 = last safe moment), hungriest first
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= 5),
            key=lambda c: -c.steps_since_meal,
        )
        eat_ids = set(id(c) for c in hungry[:max(0, wheat)])
        remaining_wheat = wheat - len(eat_ids)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2) spawn warriors aggressively; spawn farmers only if population is tiny
        spawn_ids = []
        if step >= 1 and remaining_wheat >= 12 and len(idle) >= 2:
            candidates = sorted(idle, key=lambda c: 0 if c.role == "Farmer" else 1)
            spawn_ids = [id(candidates[0]), id(candidates[1])]
            remaining_wheat -= 12
            idle = idle[2:]
            if n_all <= 3 and remaining_wheat >= 10 and len(idle) >= 2:
                candidates = sorted(idle, key=lambda c: 1 if c.role == "Warrior" else 0)
                spawn_ids += [id(candidates[0]), id(candidates[1])]
                remaining_wheat -= 10
                idle = idle[2:]

        # 3) all freshly-fed warriors raid as one wave (burst damage avoids regen)
        economy_ok = remaining_wheat >= n_all
        for c in components:
            if id(c) in eat_ids:
                environment.assign_group(c, "eat")
            elif id(c) in spawn_ids:
                environment.assign_group(c, "spawn warrior")
            elif c.role == "Warrior" and economy_ok:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
```