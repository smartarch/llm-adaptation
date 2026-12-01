## Changes

The starvation happened because spawning drained wheat below the amount needed to feed everyone that step (many villagers eat simultaneously, each consuming 1 wheat). Fix: stricter wheat accounting — never spawn or send warriors to the Cave unless wheat stays above ~2 meals per villager after the operation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_farmers = sum(1 for f in environment.farmers)
        total_villagers = total_warriors + total_farmers
        # keep enough wheat for ~2 meals per villager at all times
        reserve = total_villagers * 2 + 2
        spawn_w = 0
        spawn_f = 0
        ready = total_warriors >= 5 and wheat >= reserve + 6

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                if ready:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                continue

            # Farmer
            # 1) pump warriors (pairs) to build the assault force
            if total_warriors + spawn_w < 8 and \
                    wheat - 12 * (spawn_w + 1) >= reserve:
                environment.assign_group(c, "spawn warrior")
                spawn_w += 1
                continue
            # 2) build the economy early
            if total_farmers < 6 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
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