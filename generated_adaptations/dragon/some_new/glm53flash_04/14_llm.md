## Changes

Diagnosis: spawn groups need **two** villagers, but warriors in the Village were immediately sent to the Cave, so "spawn warrior" pairs almost never formed. Also the rotation sync left the Dragon unattacked for stretches, letting it regenerate.

New plan:

- **Build the farmer economy first**: farmers spawn farmers (in pairs) until ~6 farmers, giving ~30 wheat/step.
- **Spawn warriors continuously from farmer pairs** (never from warriors, so warriors aren't blocked in the Village): one pair spawns a warrior each step whenever affordable and the warrior count is below 8. Since newly spawned warriors start fed and arrive at the Cave over successive steps, attack waves are staggered — the Dragon is attacked nearly every step, canceling regeneration.
- **All warriors in the Village go to the Cave** (never delayed by spawning).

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
        reserve = total_villagers + 2
        spawn_w = 0
        spawn_f = 0

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                # warriors never spawn; they either attack or farm while waiting
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                continue

            # Farmer: build economy first
            if total_farmers < 6 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            # then continuously pump out warriors (staggered, fed at spawn)
            if total_warriors + spawn_w < 8 and \
                    wheat - 12 * (spawn_w + 1) >= reserve:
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