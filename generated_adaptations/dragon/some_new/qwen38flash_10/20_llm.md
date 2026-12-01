

Looking at the failures, I see several critical issues:

1. **"Not enough wheat for eat"**: I blindly assign to "eat" without checking wheat availability, causing invalid assignments and unassigned components.
2. **Starvation**: I don't reserve enough wheat for upcoming meals before spending on spawning.
3. **"no_initial_warriors" not spawning**: My conservative reserve logic prevents any spawning early on.

The fix requires proper wheat budget tracking: meals first, then reserve for upcoming meals, then spawn with true surplus. And only add to `assigned` set if the assignment is actually valid.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for v in components:
            if v.steps_since_meal >= 4 or v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_w = [w for w in environment.warriors if w.hp > 0]
        all_f = [f for f in environment.farmers if f.hp > 0]
        total_alive = len(all_w) + len(all_f)
        w_in_cave = sum(1 for w in all_w if w.location == "Cave")
        f_in_cave = sum(1 for f in all_f if f.location == "Cave")

        eaters, w_free, f_free = [], [], []
        for v in components:
            if v.steps_since_meal >= 4:
                eaters.append(v)
            elif v.role == "Warrior":
                w_free.append(v)
            else:
                f_free.append(v)

        # Track what wheat we've committed
        wheat_left = wheat

        # 1) Assign eaters ONLY if wheat is available
        actual_eaters = []
        for v in eaters:
            if wheat_left >= 1:
                environment.assign_group(v, "eat")
                wheat_left -= 1
                actual_eaters.append(v)
            # If no wheat, they'll be assigned to farm below

        # 2) Reserve wheat for upcoming meals.
        #    All villagers (village + cave) with s_m >= 2 will likely need to eat
        #    within the next 3-4 steps. Each needs 1 wheat.
        upcoming = []
        for w in environment.warriors:
            if w.hp > 0 and w.steps_since_meal >= 2 and w not in actual_eaters:
                upcoming.append(w)
        for f in environment.farmers:
            if f.hp > 0 and f.steps_since_meal >= 2 and f not in actual_eaters:
                upcoming.append(f)
        # Reserve 1 wheat per upcoming meal, but cap it
        reserve = len(upcoming)
        surplus = max(0, wheat_left - reserve)

        # 3) Spawning: use farmers first to preserve warriors
        spawn_pool = f_free + w_free
        # Remove already-eaten villagers from pool
        spawn_pool = [v for v in spawn_pool if v not in actual_eaters]
        # Remove eaters who couldn't eat (no wheat) - they need to farm
        spawn_pool = [v for v in spawn_pool if v not in eaters or v in actual_eaters]
        n_pool = len(spawn_pool)

        idx = 0
        # How many pairs can we make? Keep at least 1 for farming if total > 2
        if total_alive <= 2 and n_pool >= 2:
            max_pairs = n_pool // 2
        elif n_pool >= 2:
            max_pairs = (n_pool - 1) // 2
        else:
            max_pairs = 0

        target_warriors = 6
        deficit_w = max(0, target_warriors - len(all_w))

        # Spawn warriors aggressively when short
        spawn_w = 0
        if surplus >= 12 and max_pairs >= 1 and deficit_w > 0:
            if len(all_w) == 0:
                spawn_w = min(max_pairs, surplus // 12, 2)
            elif len(all_w) <= 3:
                spawn_w = min(max_pairs, surplus // 12, 2)
            else:
                spawn_w = min(max_pairs, surplus // 12, 1)

        for i in range(spawn_w):
            environment.assign_group(spawn_pool[idx], "spawn warrior")
            environment.assign_group(spawn_pool[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12

        # Spawn farmers if population < 5 and we can
        while total_alive < 5 and (n_pool - idx) >= 2 and surplus >= 10:
            environment.assign_group(spawn_pool[idx], "spawn farmer")
            environment.assign_group(spawn_pool[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10

        remaining = spawn_pool[idx:]
        # Also add eaters who couldn't eat (no wheat) - they must farm
        stranded = [v for v in eaters if v not in actual_eaters]

        rem_w = sorted(
            [v for v in remaining if v.role == "Warrior"],
            key=lambda v: v.steps_since_meal
        )
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # 4) Send warriors to cave
        target_cave = 4
        if dragon_hp <= 25:
            target_cave = 99
        elif dragon_hp <= 40:
            target_cave = 5

        deficit = max(0, target_cave - w_in_cave)

        if step <= 4:
            send_rate = 3
        elif len(all_w) <= 2 and len(rem_w) > 0:
            send_rate = 99
        elif deficit >= 3:
            send_rate = 3
        elif deficit >= 1:
            send_rate = 2
        else:
            send_rate = 1

        send_count = min(len(rem_w), deficit, send_rate)

        assigned_ids = set(id(v) for v in actual_eaters)
        assigned_ids.update(id(spawn_pool[i]) for i in range(idx))

        for i, v in enumerate(rem_w):
            if id(v) in assigned_ids:
                continue
            if i < send_count:
                environment.assign_group(v, "cave")
                assigned_ids.add(id(v))
            else:
                environment.assign_group(v, "farm")
                assigned_ids.add(id(v))

        # 5) Farmers: farm or rush in endgame
        attackers_next = w_in_cave + send_count
        for v in rem_f:
            if id(v) in assigned_ids:
                continue
            if dragon_hp <= 12:
                environment.assign_group(v, "cave")
            elif attackers_next == 0 and len(all_w) == 0:
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")
            assigned_ids.add(id(v))

        # 6) Assign stranded (couldn't eat, no wheat)
        for v in stranded:
            if id(v) not in assigned_ids:
                environment.assign_group(v, "farm")
                assigned_ids.add(id(v))

        # 7) Emergency: guarantee someone attacks
        if attackers_next == 0 and dragon_hp > 3:
            for v in rem_w[send_count:]:
                if id(v) not in assigned_ids:
                    environment.assign_group(v, "cave")
                    assigned_ids.add(id(v))
            for v in rem_f:
                if id(v) not in assigned_ids and v.steps_since_meal < 3:
                    environment.assign_group(v, "cave")
                    assigned_ids.add(id(v))

        # 8) Catch-all: every component must be assigned
        for v in components:
            if id(v) not in assigned_ids:
                environment.assign_group(v, "farm")
                assigned_ids.add(id(v))
```