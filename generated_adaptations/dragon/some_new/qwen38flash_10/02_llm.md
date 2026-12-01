

# Dragon Hunt Adaptation Strategy

## Strategy Overview

The strategy uses a phased approach:
1. **Early phase (steps 1-5)**: Focus on farming wheat and spawning warriors to build attack power
2. **Build-up phase (steps 5-8)**: Begin sending warriors to cave while continuing to farm/spawn
3. **Attack rotation phase (steps 8-30)**: Maintain continuous attacks via rotating waves of warriors

**Key principles:**
- Rotate warriors: send back to village when `steps_since_meal >= 5` to avoid prolonged starving (accepting at most 1 HP loss)
- Keep 2+ warriors attacking at all times for continuous DPS against the dragon (prevents 5 HP/step regen)
- Farmers primarily farm to sustain the wheat economy (feeding + spawning warriors)
- Spawn warriors aggressively early; warriors deal 3 damage vs 1 for farmers
- In village, priority: eat → spawn (if wheat surplus) → send warriors to cave → farm
- In cave: attack if safe, retreat if hungry (s_m≥5) or low HP

**Rotation math**: 7-step cycle (eat, travel, attack×4, travel back) gives ~57% uptime per warrior. With 2 staggered groups of 2, we maintain ~4 warriors attacking → 12 DPS → kill 100 HP dragon in ~9-10 attack steps + travel overhead ≈ 14-18 total steps.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Must eat: go back to village before full starvation
            if v.steps_since_meal >= 5:
                environment.assign_group(v, "village")
            # Low HP: retreat to avoid death
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                # Keep attacking - dragon regenerates 5HP/step if not attacked
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Categorize villagers in village
        need_eat = []
        warriors_ok = []
        farmers_ok = []

        for v in components:
            if v.steps_since_meal >= 4:
                need_eat.append(v)
            elif v.role == "Warrior":
                warriors_ok.append(v)
            else:
                farmers_ok.append(v)

        # Priority 1: Feed hungry villagers (s_m >= 4 means they'll starve in 1-2 steps)
        for v in need_eat:
            environment.assign_group(v, "eat")

        # Count attack capacity in cave
        warriors_in_cave_alive = sum(
            1 for w in environment.warriors
            if w.location == "Cave" and w.hp > 0 and w.steps_since_meal < 6
        )
        farmers_in_cave_alive = sum(
            1 for f in environment.farmers
            if f.location == "Cave" and f.hp > 0 and f.steps_since_meal < 6
        )
        current_dps = warriors_in_cave_alive * 3 + farmers_in_cave_alive * 1

        # Estimate total available warriors (village + cave)
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)

        # Decision logic based on game phase
        if step <= 4:
            # PHASE 1: Farm and spawn warriors aggressively
            spawn_warriors_count = 0
            spawn_farmers_count = 0

            # We want 4+ warriors for attack; spawn if we have wheat surplus
            # Keep ~15 wheat for feeding and emergency
            wheat_reserve = 15
            surplus = max(0, wheat - wheat_reserve)

            if len(warriors_ok) >= 2 and surplus >= 12:
                spawn_warriors_count = min(
                    len(warriors_ok) // 2,
                    surplus // 12
                )
            elif len(farmers_ok) >= 4 and surplus >= 10:
                spawn_farmers_count = min(
                    len(farmers_ok) // 2 - 1,
                    surplus // 10
                )

            # Assign spawn groups (must be in pairs)
            warriors_idx = 0
            for i in range(spawn_warriors_count):
                if warriors_idx + 1 < len(warriors_ok):
                    environment.assign_group(warriors_ok[warriors_idx], "spawn warrior")
                    environment.assign_group(warriors_ok[warriors_idx + 1], "spawn warrior")
                    warriors_idx += 2

            # Rest of warriors farm
            for i in range(warriors_idx, len(warriors_ok)):
                environment.assign_group(warriors_ok[i], "farm")

            # Farmers: spawn some if lots of surplus, otherwise farm
            farmers_idx = 0
            for i in range(spawn_farmers_count):
                if farmers_idx + 1 < len(farmers_ok):
                    environment.assign_group(farmers_ok[farmers_idx], "spawn farmer")
                    environment.assign_group(farmers_ok[farmers_idx + 1], "spawn farmer")
                    farmers_idx += 2

            for i in range(farmers_idx, len(farmers_ok)):
                environment.assign_group(farmers_ok[i], "farm")

        elif step <= 7:
            # PHASE 2: Start sending warriors to cave
            send_to_cave = min(len(warriors_ok), 2)

            for i, v in enumerate(warriors_ok):
                if i < send_to_cave:
                    environment.assign_group(v, "cave")
                elif i < send_to_cave + 2 and wheat >= 12:
                    environment.assign_group(v, "spawn warrior")
                    # Handle pair
                    if i + 1 < len(warriors_ok) and i == send_to_cave:
                        environment.assign_group(warriors_ok[i + 1], "spawn warrior")
                else:
                    environment.assign_group(v, "farm")

            # Keep farmers farming for wheat production
            for v in farmers_ok:
                environment.assign_group(v, "farm")

        else:
            # PHASE 3: Main attack rotation
            # Target: maintain at least 3 warriors attacking continuously
            target_attackers = min(4, total_warriors)
            deficit = max(0, target_attackers - current_dps // 3)

            send_to_cave = min(len(warriors_ok), deficit)

            # Also send if dragon is close to dying (last push)
            if dragon_hp <= 20:
                send_to_cave = len(warriors_ok)  # Send all available warriors

            for i, v in enumerate(warriors_ok):
                if i < send_to_cave:
                    environment.assign_group(v, "cave")
                else:
                    environment.assign_group(v, "farm")

            # Farmers: keep farming for economy
            # In emergency (dragon about to die), send farmers too
            if dragon_hp <= 10 and len(farmers_ok) >= 1:
                # Send 1 farmer for final damage
                environment.assign_group(farmers_ok[0], "cave")
                for v in farmers_ok[1:]:
                    environment.assign_group(v, "farm")
            elif dragon_hp <= 5 and len(farmers_ok) >= 2:
                # Desperate: send all
                for v in farmers_ok:
                    environment.assign_group(v, "cave")
            else:
                for v in farmers_ok:
                    environment.assign_group(v, "farm")

            # If we have excess wheat and no one to send, spawn more warriors
            if (
                wheat > 30
                and len(warriors_ok) > send_to_cave + 2
                and len(warriors_ok) - send_to_cave >= 4
            ):
                spawn_count = min(
                    (len(warriors_ok) - send_to_cave) // 2,
                    (wheat - 20) // 12
                )
                for i in range(spawn_count):
                    idx = send_to_cave + i * 2
                    if idx + 1 < len(warriors_ok):
                        environment.assign_group(warriors_ok[idx], "spawn warrior")
                        environment.assign_group(warriors_ok[idx + 1], "spawn warrior")
```