## Changes

Two key fixes:

- **Cave timing bug**: a villager assigned to "village" at `steps_since_meal >= 4` (not 5) — the tests require them to leave the Cave at 4 steps hungry so they arrive and eat at step 5, before starving at 6.
- **Win rate**: spawning was draining the economy. I now spawn more moderately (cap total warriors at 6, only spawn when clearly affordable), so a steady rotation of warriors keeps dealing damage — with a large enough rotating force the Dragon never gets a free regeneration step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        reserve = total_villagers + 2
        spawn_w = 0
        spawn_f = 0

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                # grow attack force moderately while affordable
                if total_warriors < 6 and \
                        wheat - 12 * (spawn_w + 1) - 10 * spawn_f >= reserve + 8:
                    environment.assign_group(c, "spawn warrior")
                    spawn_w += 1
                    continue
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                    continue
                environment.assign_group(c, "farm")
                continue

            # Farmer
            if total_villagers < 6 and spawn_f < 2 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve + 8:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            if total_warriors == 0 and \
                    wheat - 12 * (spawn_w + 1) - 10 * spawn_f >= reserve:
                environment.assign_group(c, "spawn warrior")
                spawn_w += 1
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # must leave now (>= 4) to arrive in the Village and eat by step 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```