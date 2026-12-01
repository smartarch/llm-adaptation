The starvation cases happen when wheat runs short: too many villagers need to eat at once and the raid drained the stock. Fix: eat a step earlier (`>= 4` in village) to build margin, and only allow raids/spawning when the remaining wheat comfortably covers the whole population's food cycle. That should also prevent the lost games caused by an economy collapse.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)

        # 1) feed anyone at 4 or more (hungriest first), limited by wheat
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= 4),
            key=lambda c: -c.steps_since_meal,
        )
        eat_ids = set(id(c) for c in hungry[:max(0, wheat)])
        remaining_wheat = wheat - len(eat_ids)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2) spawning only when the food situation is completely safe
        spawn_ids = []
        food_safe = remaining_wheat >= 2 * n_all + 4
        if step >= 1 and food_safe and remaining_wheat >= 12 and len(idle) >= 2:
            candidates = sorted(idle, key=lambda c: 0 if c.role == "Farmer" else 1)
            spawn_ids = [id(candidates[0]), id(candidates[1])]
            remaining_wheat -= 12
            idle = idle[2:]
            if remaining_wheat >= 2 * n_all + 12 and len(idle) >= 2:
                candidates = sorted(idle, key=lambda c: 1 if c.role == "Warrior" else 0)
                spawn_ids += [id(candidates[0]), id(candidates[1])]
                idle = idle[2:]

        # 3) raid only when wheat comfortably covers everyone's next meals
        economy_ok = remaining_wheat >= 2 * n_all + 2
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