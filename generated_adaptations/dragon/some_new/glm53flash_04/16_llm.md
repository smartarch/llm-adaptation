## Changes

The logs show the Dragon killed/eaten all our warriors ("no Warriors at step N"), and afterwards nothing could spawn warriors since only warriors were allowed into the spawn-warrior pool in practice. Fixes:

- **Farmers can spawn warriors too** — critical when all warriors are dead. Each step, up to two pairs of farmers spawn warriors if affordable.
- **Continuous warrior replacement**: warrior cap raised and spawning continues the whole game, offsetting the Dragon eating villagers (~20% per step with several in the Cave).
- **All Village warriors head to the Cave** whenever wheat allows; with a large rotating pool the Dragon is attacked nearly every step, so its 5 HP regeneration rarely triggers and damage accumulates at 3–4 attacks per step — enough to kill a 100 HP Dragon well within 30 steps.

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
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                continue

            # Farmer
            # 1) keep the attack force staffed (pairs spawn warriors)
            if total_warriors + spawn_w < 10 and \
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