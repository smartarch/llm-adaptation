## Changes

The core issue is that we never accumulated enough simultaneous attackers. The Dragon regenerates 5 HP whenever it's unattacked, and it eats villagers, so a trickle of 1–2 warriors can never win. New plan:

- **Mass the force**: keep spawning warriors whenever wheat allows (up to 10), so the attack group is large. With ~6–8 warriors in the Cave at once and staggered eating rotations (spawned villagers start fed), damage outpaces regeneration and the Dragon dies in a handful of attack steps.
- **Endgame push**: when the Dragon is low (≤ 15 HP), even farmers go to the Cave to finish it off (they deal 1 damage each), avoiding wasted steps.
- **Economy**: farmers spawn farmers while the population is small and wheat is ample (also satisfies the optional hint), otherwise farm.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        dragon_low = environment.dragon.hp <= 15
        reserve = total_villagers + 2
        spawn_w = 0
        spawn_f = 0

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if dragon_low and wheat >= total_villagers:
                # everyone charges to finish the Dragon
                environment.assign_group(c, "cave")
                continue

            if c.role == "Warrior":
                # grow the attack force aggressively while affordable
                if total_warriors < 10 and \
                        wheat - 12 * (spawn_w + 1) >= reserve:
                    environment.assign_group(c, "spawn warrior")
                    spawn_w += 1
                    continue
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                    continue
                environment.assign_group(c, "farm")
                continue

            # Farmer
            if total_villagers < 5 and spawn_f < 2 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve + 10:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            if total_warriors == 0 and \
                    wheat - 12 * (spawn_w + 1) >= reserve:
                environment.assign_group(c, "spawn warrior")
                spawn_w += 1
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # must leave now (>= 4) to arrive in the Village and eat by step 5
            if c.steps_since_meal >= 4 and c.hp > 1:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```