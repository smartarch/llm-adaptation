

Looking at the failures, I see two core issues:

1. **`no_initial_warriors`**: With few farmers and no warriors, my spawn logic consumes ALL free villagers for spawning, leaving nobody to farm wheat. Need to ensure at least 1 villager stays farming.
2. **`seed=3`**: Warriors dying to dragon counterattacks without sufficient replacement spawning.

The fix: properly calculate how many spawn pairs can be made while keeping ≥1 villager farming, and be more aggressive with replacement spawns.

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

        eaters, w_free, f_free = [], [], []
        for v in components:
            if v.steps_since_meal >= 4:
                eaters.append(v)
            elif v.role == "Warrior":
                w_free.append(v)
            else:
                f_free.append(v)

        assigned = set()

        def assign(v, g):
            if id(v) not in assigned:
                environment.assign_group(v, g)
                assigned.add(id(v))

        # 1) Feed the hungry
        for v in eaters:
            assign(v, "eat")

        # 2) Free pool: farmers first (use them for spawning to preserve warriors)
        free = f_free + w_free
        n_free = len(free)

        # Surplus after eating this step
        surplus = max(0, wheat - len(eaters))

        # How many pairs can we form while keeping >=1 for farming?
        max_pairs = max(0, (n_free - 1) // 2) if n_free >= 1 else 0

        # 3) Spawn warriors aggressively
        spawn_w = min(max_pairs, surplus // 12)
        # Don't over-spawn beyond target
        target_warriors = 7
        if len(all_w) + spawn_w > target_warriors:
            spawn_w = max(0, target_warriors - len(all_w))

        for i in range(spawn_w):
            assign(free[2 * i], "spawn warrior")
            assign(free[2 * i + 1], "spawn warrior")

        idx = 2 * spawn_w

        # 4) Spawn farmers only if very low population and we can still farm
        if total_alive < 3:
            remaining_free = n_free - idx
            max_f_pairs = max(0, (remaining_free - 1) // 2)
            spawn_f = min(max_f_pairs, surplus // 10)
            for i in range(spawn_f):
                assign(free[idx + 2 * i], "spawn farmer")
                assign(free[idx + 2 * i + 1], "spawn farmer")
            idx += 2 * spawn_f

        remaining = free[idx:]
        rem_w = sorted(
            [v for v in remaining if v.role == "Warrior"],
            key=lambda v: v.steps_since_meal
        )
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # 5) Send warriors to cave – staggered for continuous attack coverage
        target_cave = 4
        if dragon_hp <= 25:
            target_cave = 99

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

        for i, v in enumerate(rem_w):
            if i < send_count:
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 6) Farmers farm; rush in endgame
        for v in rem_f:
            if id(v) in assigned:
                continue
            if dragon_hp <= 12:
                assign(v, "cave")
            elif dragon_hp <= 25 and v.steps_since_meal < 2 and len(rem_w) == 0:
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 7) Emergency: guarantee someone attacks if dragon is high HP
        attackers = w_in_cave + send_count
        if attackers == 0 and dragon_hp > 30:
            for v in rem_w[send_count:]:
                if id(v) not in assigned:
                    assign(v, "cave")
            for v in rem_f:
                if id(v) not in assigned and v.steps_since_meal < 3:
                    assign(v, "cave")

        # 8) Catch-all: ensure no one is unassigned
        for v in components:
            assign(v, "farm")
```