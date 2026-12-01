

Looking at the `no_initial_warriors` failure, the issue is that with zero starting warriors, the strategy doesn't spawn warriors fast enough. With only farmers, we need to be much more aggressive about spawning warriors - sacrificing farming temporarily to get attackers into the cave ASAP.

Key fixes:
1. **Lower wheat reserve** to enable spawning even with limited wheat
2. **Priority spawning when no warriors exist** - use 2 of 3+ farmers to spawn warrior pairs, keep 1 farming
3. **Send farmers to cave for emergency DPS** (1 damage) while waiting for warriors
4. **More aggressive send rates** throughout to build up attack force faster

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

        assigned = set()

        def assign(v, group):
            if id(v) not in assigned:
                environment.assign_group(v, group)
                assigned.add(id(v))

        # 1) Feed the hungry
        for v in eaters:
            assign(v, "eat")

        # 2) Surplus wheat - use minimal reserve
        eat_cost = len(eaters)
        # Only reserve enough for the eaters this step + small buffer
        reserve = eat_cost + max(1, total_alive // 6)
        surplus = max(0, wheat - reserve)

        # 3) Spawning strategy
        # Build spawn pool: prefer using farmers for spawning (preserve warriors for cave)
        all_free = f_free + w_free
        idx = 0
        spawned_w = 0
        spawned_f = 0

        # Aggressively spawn warriors, especially when we have none or few
        max_spawn_w = 3
        # If no warriors at all, prioritize spawning even more
        if len(all_w) == 0 and len(all_free) >= 4:
            max_spawn_w = 2  # spawn 2 warrior pairs (4 farmers consumed, get 2 warriors)

        while idx + 1 < len(all_free) and surplus >= 12 and spawned_w < max_spawn_w:
            assign(all_free[idx], "spawn warrior")
            assign(all_free[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12
            spawned_w += 1
            if len(all_w) + spawned_w >= 8:
                break

        # Spawn farmers only if very low population (< 3 villagers total)
        while total_alive < 3 and idx + 1 < len(all_free) and surplus >= 10:
            assign(all_free[idx], "spawn farmer")
            assign(all_free[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10
            spawned_f += 1

        remaining = all_free[idx:]
        rem_w = sorted([v for v in remaining if v.role == "Warrior"],
                       key=lambda v: v.steps_since_meal)
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # 4) Send warriors to cave - aggressive deployment
        target_cave = 4
        if dragon_hp <= 25:
            target_cave = 99
        elif dragon_hp <= 40:
            target_cave = 6

        deficit = max(0, target_cave - w_in_cave)

        # Dynamic send rate
        if step <= 3:
            send_rate = 3
        elif len(all_w) <= 1 and len(rem_w) > 0:
            send_rate = 99  # only warriors we have - send immediately!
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

        # 5) Farmers: farm normally, but contribute when needed
        # If no warriors will be attacking, send farmers for 1 damage each
        will_have_attackers = (w_in_cave + f_in_cave + send_count) > 0

        for v in rem_f:
            if id(v) in assigned:
                continue
            if dragon_hp <= 12:
                assign(v, "cave")
            elif not will_have_attackers and len(all_w) == 0:
                # No warriors at all - send farmers to deal chip damage
                assign(v, "cave")
            elif not will_have_attackers and dragon_hp > 60:
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 6) Final safety: ensure nobody is left unassigned
        for v in components:
            if id(v) not in assigned:
                assign(v, "farm")
```