**Fixes:**
1. **Repeated assignment bug:** farmers assigned to "farm" were later also assigned to "spawn warrior". Now spawners are chosen only from villagers not yet assigned.
2. **Win rate 0%:** the wheat threshold (20) was too conservative, so warriors rarely went to the cave. Now warriors travel to the cave whenever wheat covers a reserve (one meal per villager plus a small buffer), so the dragon is attacked much sooner and continuously. Spawning is also more aggressive: spawn warriors when none exist, spawn farmers when population is small and wheat is plentiful.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.farmers) + len(environment.warriors)
        dragon_alive = environment.dragon.hp > 0
        warriors_exist = any(w.hp > 0 for w in environment.warriors)

        reserve = total_villagers + 2  # meals for everyone + small buffer

        assigned = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        unassigned = [c for c in components if id(c) not in assigned]

        # Spawn: warriors if none exist, otherwise farmers when population is small
        spawns = 0
        if dragon_alive:
            if not warriors_exist and wheat >= reserve + 12:
                spawns = min(2, len(unassigned))
            elif total_villagers < 5 and wheat >= reserve + 10 and len(environment.farmers) >= 2:
                spawns = min(2, len(unassigned))
        spawners = unassigned[:spawns]
        for c in spawners:
            environment.assign_group(c, "spawn warrior" if not warriors_exist else "spawn farmer")
            assigned.add(id(c))
        if spawns:
            wheat -= 12 if not warriors_exist else 10

        unassigned = [c for c in components if id(c) not in assigned]

        for c in unassigned:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
            else:
                # Warriors head to the cave once wheat covers a reserve
                if dragon_alive and wheat >= reserve + 6:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Travel home takes 1 step; eat in village at level 4 -> leave at 3
            if c.steps_since_meal >= 3 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```