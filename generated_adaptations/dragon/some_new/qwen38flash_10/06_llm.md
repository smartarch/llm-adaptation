

Looking at the analysis, the main bottlenecks are:
1. **Setup phase too slow** - not spawning warriors aggressively enough
2. **Too few warriors attacking simultaneously** - need 4+ for sustained 12+ DPS to outpace 5 HP/step regen
3. **No natural stagger** - warriors all arrive/leave at the same time creating gaps

**Improvements:**
- **Aggressive early spawning**: Always spawn warriors up to target 6, using farmer pairs first to preserve warrior pool
- **Staggered deployment**: Limit to 1 warrior sent per step (except endgame) so their attack cycles naturally offset, keeping ~3-4 attacking at all times
- **Higher cave target (4-5)**: Sustained 12-15 DPS → kill 100 HP in ~8 attack steps after setup
- **Farmer emergency push** in final phase when dragon ≤15 HP

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for v in components:
            # s_m >= 4 in cave: must leave now. Travel→arrive at s_m=5→eat. Safe.
            if v.steps_since_meal >= 4 or v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        alive_w = [w for w in environment.warriors if w.hp > 0]
        alive_f = [f for f in environment.farmers if f.hp > 0]
        total = len(alive_w) + len(alive_f)
        w_in_cave = sum(1 for w in alive_w if w.location == "Cave")

        # Categorize village villagers
        eaters = []
        w_free = []
        f_free = []
        for v in components:
            if v.steps_since_meal >= 4:
                eaters.append(v)
            elif v.role == "Warrior":
                w_free.append(v)
            else:
                f_free.append(v)

        # 1) Feed the hungry
        for v in eaters:
            environment.assign_group(v, "eat")

        # 2) Aggressive spawning: target 6 warriors
        reserve = max(total, 1)
        eat_cost = len(eaters)
        surplus = max(0, wheat - eat_cost - reserve)

        # Spawn order: use farmer pairs first (preserve warriors)
        all_free = f_free + w_free
        free_count = len(all_free)

        target_warriors = 6
        spawn_w = 0
        spawn_f = 0

        # Spawn warriors up to target, consuming 12 wheat and 2 villagers each
        while (len(alive_w) + spawn_w < target_warriors
               and free_count - 2 * (spawn_w + spawn_f) >= 2
               and surplus >= 12
               and spawn_w < 3):
            spawn_w += 1
            surplus -= 12

        # Spawn farmers to keep population healthy (≥4)
        while (total - (spawn_w + spawn_f) < 4
               and free_count - 2 * (spawn_w + spawn_f) >= 2
               and surplus >= 10):
            spawn_f += 1
            surplus -= 10

        # Assign spawn groups (consumes pairs)
        idx = 0
        for _ in range(spawn_w):
            if idx + 1 < len(all_free):
                environment.assign_group(all_free[idx], "spawn warrior")
                environment.assign_group(all_free[idx + 1], "spawn warrior")
                idx += 2
        for _ in range(spawn_f):
            if idx + 1 < len(all_free):
                environment.assign_group(all_free[idx], "spawn farmer")
                environment.assign_group(all_free[idx + 1], "spawn farmer")
                idx += 2

        remaining = all_free[idx:]
        rem_w = [v for v in remaining if v.role == "Warrior"]
        rem_f = [v for v in remaining if v.role != "Warrior"]
        # Sort by hunger ascending - send least hungry to cave first for max uptime
        rem_w.sort(key=lambda v: v.steps_since_meal)

        # 3) Send warriors to cave with STAGGER (1 per step) for offset cycles
        target_cave = 4
        if dragon_hp <= 30:
            target_cave = 6
        elif dragon_hp <= 15:
            target_cave = 10

        deficit = max(0, target_cave - w_in_cave)
        per_step_limit = 1
        if step <= 4 or dragon_hp <= 25:
            per_step_limit = 2  # ramp up faster early or push hard late

        send_count = min(len(rem_w), deficit, per_step_limit)

        for i, v in enumerate(rem_w):
            if i < send_count:
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")

        # 4) Farmers: farm normally; rush cave in endgame
        for v in rem_f:
            if dragon_hp <= 10:
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")
```