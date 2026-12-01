

Looking at the failures:

1. **Repeated assignments**: The emergency section at the end reassigns components that were already assigned to "farm". I need to track which components have been assigned.
2. **no_initial_warriors**: The spawn logic needs to work when there are only farmers available, and the emergency path shouldn't re-assign already-assigned components.

The fix is to track assignments explicitly and never assign a component twice.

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

        # Track which components have been assigned
        assigned = set()

        def assign(v, group):
            environment.assign_group(v, group)
            assigned.add(id(v))

        # 1) Feed the hungry first
        for v in eaters:
            assign(v, "eat")

        # 2) Compute surplus wheat
        reserve = max(total_alive, 1) + len(eaters)
        surplus = max(0, wheat - reserve)

        # 3) Spawn warriors aggressively
        all_free = f_free + w_free
        spawn_w = 0
        spawn_f = 0
        idx = 0

        # Spawn up to 3 warrior pairs per step
        while spawn_w < 3 and idx + 1 < len(all_free) and surplus >= 12:
            assign(all_free[idx], "spawn warrior")
            assign(all_free[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12
            spawn_w += 1

        # Spawn farmers to maintain population >= 4
        while total_alive - spawn_w - spawn_f < 4 and idx + 1 < len(all_free) and surplus >= 10:
            assign(all_free[idx], "spawn farmer")
            assign(all_free[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10
            spawn_f += 1

        # Remaining unassigned villagers
        remaining = all_free[idx:]
        rem_w = [v for v in remaining if v.role == "Warrior"]
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # Sort warriors by hunger (send least hungry to cave)
        rem_w.sort(key=lambda v: v.steps_since_meal)

        # 4) Decide how many warriors to send to cave
        target_cave = 5
        if dragon_hp <= 25:
            target_cave = 99

        deficit = max(0, target_cave - w_in_cave)

        # Send rate: aggressive early, adaptive later
        if step <= 6:
            send_rate = 3
        elif deficit >= 4:
            send_rate = 3
        elif deficit >= 2:
            send_rate = 2
        else:
            send_rate = 1

        send_count = min(len(rem_w), deficit, send_rate)

        for i, v in enumerate(rem_w):
            if i < send_count:
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 5) Farmers: farm normally, rush in endgame
        for v in rem_f:
            if id(v) in assigned:
                continue
            if dragon_hp <= 12:
                assign(v, "cave")
            elif dragon_hp <= 25 and v.steps_since_meal < 2:
                assign(v, "cave")
            elif w_in_cave + f_in_cave == 0 and len(all_w) == 0 and len(all_f) > 2:
                # No warriors exist and dragon needs attacking - send a farmer
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 6) Emergency: if nobody is attacking, send unassigned warriors/farmers
        attackers_now = w_in_cave + f_in_cave
        # Also count warriors we're sending this step
        attackers_after_send = attackers_now + send_count
        # Count warriors in village that will be in cave next step after sending
        unassigned_w = [v for v in rem_w[send_count:] if id(v) not in assigned]

        if attackers_after_send == 0 and dragon_hp > 5:
            # Send all remaining unassigned warriors to cave
            for v in unassigned_w:
                assign(v, "cave")
            # If still nothing, send farmers that haven't been assigned
            if w_in_cave + send_count == 0 and all_w == []:
                for v in rem_f:
                    if id(v) not in assigned and v.steps_since_meal < 3:
                        assign(v, "cave")
```