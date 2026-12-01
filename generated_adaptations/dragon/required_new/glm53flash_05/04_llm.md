The previous implementation had broken spawn-bookkeeping (components could be left unassigned or sent to "eat" without wheat). I rewrote it with a simple, robust scheme:

**Village:** Hungry villagers (`steps_since_meal >= 3`, hungriest first) are sent to "eat", but at most as many as the wheat stock allows (never an invalid assignment). Everyone else: warriors go to the "cave" when the wheat stock is a comfortable multiple of the population (so they can be fed when they return); farmers "farm". If wheat is very abundant, two farmers are sent to "spawn warrior" to speed up the kill.

**Cave:** Everyone "attack"s (keeping up damage prevents dragon regeneration), except villagers whose `steps_since_meal >= 4` — they head back to the "village" one step before starving, arriving just in time to eat.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                # leave now: travel takes 1 step, then eat in the village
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

        # 2) spawning: with a large surplus, convert two villagers into a warrior
        spawn_ids = []
        if step >= 3 and remaining_wheat >= 30:
            candidates = [c for c in components if id(c) not in eat_ids]
            candidates.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
            if len(candidates) >= 2:
                spawn_ids = [id(candidates[0]), id(candidates[1])]
                remaining_wheat -= 12

        # 3) warriors raid when the economy is comfortable, otherwise everyone farms
        economy_ok = remaining_wheat >= 3 * n_all + 5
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