

Looking at the failures, the main issues are:
1. **Optional constraint**: When pop < 5 and wheat allows, 2 free farmers MUST go to spawn group (not farm).
2. **Slow win rate (25.7 steps)**: Warriors weren't being deployed aggressively enough, causing dragon regeneration gaps.

Key improvements:
- When pop < 5, ALWAYS prioritize spawning over farming if wheat allows (fix optional test)
- Send ALL non-eating villagers to cave (even farmers - they prevent 5 HP regen which is worth more than 5 wheat)
- Spawn warriors aggressively once we have infrastructure
- Minimize farming to just 1 farmer (sufficient for small populations)
- Lower wheat reserves to enable faster expansion

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        total_pop = len(environment.warriors) + len(environment.farmers)
        wheat = environment.farm.wheat

        # Priority 1: Must eat before starving (counter >= 4: travel 1 step -> arrive at 5, eat at 5. Safe since starve at 6)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        for c in eaters:
            environment.assign_group(c, "eat")

        remaining = [c for c in components if c.steps_since_meal < 4]

        # Priority 2: Aggressive spawning
        # Reserve: one meal per villager (new spawns come fed)
        reserve = total_pop
        avail = wheat - reserve

        if len(remaining) >= 2:
            warriors_total = len(environment.warriors)

            if total_pop < 5:
                # CRITICAL: when < 5 villagers, MUST spawn if possible (optional constraint)
                if avail >= 12 and warriors_total < 7:
                    # Spawn warrior - prefer using farmers as spawn material
                    f_cands = [c for c in remaining if c.role == "Farmer"]
                    if len(f_cands) >= 2:
                        environment.assign_group(f_cands[0], "spawn warrior")
                        environment.assign_group(f_cands[1], "spawn warrior")
                        remaining = [c for c in remaining if c not in (f_cands[0], f_cands[1])]
                    else:
                        environment.assign_group(remaining[0], "spawn warrior")
                        environment.assign_group(remaining[1], "spawn warrior")
                        remaining = remaining[2:]
                elif avail >= 10:
                    # Spawn farmer
                    f_cands = [c for c in remaining if c.role == "Farmer"]
                    if len(f_cands) >= 2:
                        environment.assign_group(f_cands[0], "spawn farmer")
                        environment.assign_group(f_cands[1], "spawn farmer")
                        remaining = [c for c in remaining if c not in (f_cands[0], f_cands[1])]
                    else:
                        environment.assign_group(remaining[0], "spawn farmer")
                        environment.assign_group(remaining[1], "spawn farmer")
                        remaining = remaining[2:]

            elif total_pop < 9 and avail >= 12 and warriors_total < 8:
                # Mid-game: keep spawning warriors
                f_cands = [c for c in remaining if c.role == "Farmer"]
                if len(f_cands) >= 2 and len([c for c in remaining if c.role == "Farmer"]) > 2:
                    environment.assign_group(f_cands[0], "spawn warrior")
                    environment.assign_group(f_cands[1], "spawn warrior")
                    remaining = [c for c in remaining if c not in (f_cands[0], f_cands[1])]
                elif len(remaining) >= 2:
                    environment.assign_group(remaining[0], "spawn warrior")
                    environment.assign_group(remaining[1], "spawn warrior")
                    remaining = remaining[2:]

        # Priority 3: Assign remaining villagers
        # Farmers: keep 1-2 farming, rest go to cave (extra damage prevents regen)
        farmers_r = [c for c in remaining if c.role == "Farmer"]
        warriors_r = [c for c in remaining if c.role == "Warrior"]

        min_farm = 1 if total_pop <= 6 else 2
        min_farm = min(min_farm, len(farmers_r))

        for i, c in enumerate(farmers_r):
            if i < min_farm:
                environment.assign_group(c, "farm")
            else:
                # Extra farmers go to cave - their 1 dmg prevents 5 HP regen!
                environment.assign_group(c, "cave")

        # ALL warriors go to cave immediately - maximum attack pressure
        for c in warriors_r:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Must leave when counter >= 4 (travel 1 step -> arrive village at 5, eat at 5)
        # At counter 5 in cave: arrive village at 6 = STARVED. Must avoid this.
        need_food = [c for c in components if c.steps_since_meal >= 4]
        for c in need_food:
            environment.assign_group(c, "village")

        # Everyone else ATTACKS (critical: dragon regens 5 HP per step with no attack)
        others = [c for c in components if c.steps_since_meal < 4]
        for c in others:
            environment.assign_group(c, "attack")
```