## Changes

The previous strategy was too passive: warriors oscillated between Cave and Village and rarely mustered enough damage, and spawning was gated too strictly. New approach:

- Warriors go to the Cave aggressively (as soon as there's a small wheat reserve) and stay attacking until they must head home to eat (`steps_since_meal >= 4`, so they arrive at 5 and eat at 5 — safe).
- Warriors are spawned early and continuously (any two villagers can spawn), so a steady attack force is maintained even if the Dragon kills some.
- Farmers spawn farmers early to grow the economy, then farm.
- Eating is strictly scheduled: anyone in the Village with `steps_since_meal >= 5` eats first.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        # reserve one meal per villager for safety
        reserve = total_villagers + 2
        spawn_w = 0
        spawn_f = 0

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                # keep spawning warriors while the force is small
                if total_warriors < 4 and wheat - 12 * (spawn_w + 1) - 12 * spawn_f >= reserve:
                    environment.assign_group(c, "spawn warrior")
                    spawn_w += 1
                    continue
                # attack whenever we can afford a small reserve
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                    continue
                environment.assign_group(c, "farm")
                continue

            # Farmer
            # grow economy early: spawn farmers while population small
            if total_villagers < 6 and wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve and spawn_f < 2:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            # if no warriors at all, help spawn one as soon as affordable
            if total_warriors == 0 and wheat - 12 * (spawn_w + 1) - 10 * spawn_f >= reserve:
                environment.assign_group(c, "spawn warrior")
                spawn_w += 1
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # head home in time to eat (arrive at 5, eat at 5 -> safe)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```