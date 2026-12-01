

Looking at the 24.7 average, I can identify bottlenecks: too conservative with wheat reserves delays spawning, and send rates are too low in early steps causing slow buildup of attacking force. Key improvements:

1. **More aggressive early sending**: Send up to 2-3 warriors per step in first 5 steps to build cave force faster
2. **Lower wheat reserve**: Only reserve what's actually needed for imminent meals
3. **Aggressive spawning**: Up to 3 warrior spawns per step when possible
4. **Earlier endgame push**: Rush farmers at ≤20 HP instead of ≤12
5. **Continuous attack guarantee**: Never let zero attackers exist

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for v in components:
            # s_m=4: must leave now. Travel(s_m=5)→arrive village→eat. Never reaches s_m=6.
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

        # Track assignments to prevent double-assignment
        assigned = set()

        def assign(v, group):
            if id(v) not in assigned:
                environment.assign_group(v, group)
                assigned.add(id(v))

        # 1) Feed the hungry
        for v in eaters:
            assign(v, "eat")

        # 2) Compute surplus: only reserve what's needed for imminent meals
        # Each villager eats ~1 wheat per 6-step cycle, so avg cost = total/6 per step
        # But we must cover the eaters assigned this step
        immediate_eat_cost = len(eaters)
        # Reserve enough for next 2 steps of meals (conservative but not excessive)
        reserve = immediate_eat_cost + max(2, total_alive // 3)
        surplus = max(0, wheat - reserve)

        # 3) Spawn warriors aggressively (prioritize warrior spawns)
        all_free = f_free + w_free  # use farmer pairs first to preserve warriors
        idx = 0

        # Spawn up to 2 warrior pairs per step
        while idx + 1 < len(all_free) and surplus >= 12:
            assign(all_free[idx], "spawn warrior")
            assign(all_free[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12
            # Don't spawn more than needed: check if we already have enough warriors
            if len(all_w) + (idx // 2) >= 6:
                break

        # Spawn farmers to maintain economy (need at least 2 farmers for wheat production)
        while total_alive - spawns_this_step < 4 and idx + 1 < len(all_free) and surplus >= 10:
            assign(all_free[idx], "spawn farmer")
            assign(all_free[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10

        remaining = all_free[idx:]
        rem_w = sorted([v for v in remaining if v.role == "Warrior"],
                       key=lambda v: v.steps_since_meal)
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # 4) Send warriors to cave with staggered timing
        # Target: 4 warriors cycling → guarantees 1-2 attacking at all times (3-6 DPS)
        target_cave = 4

        # Endgame: rush everything
        if dragon_hp <= 20:
            target_cave = 99
        elif dragon_hp <= 35:
            target_cave = 6

        deficit = max(0, target_cave - w_in_cave)

        # Dynamic send rate: aggressive early to build force
        if step <= 3:
            send_rate = 3  # rush initial warriors ASAP
        elif step <= 6:
            send_rate = 2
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

        # 5) Farmers: farm normally, rush in endgame
        for v in rem_f:
            if id(v) in assigned:
                continue
            if dragon_hp <= 12:
                assign(v, "cave")
            elif dragon_hp <= 25 and v.steps_since_meal < 2:
                assign(v, "cave")
            elif w_in_cave + f_in_cave + send_count == 0 and dragon_hp > 5:
                # No one attacking at all - send farmers as desperate attackers
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 6) Final emergency: guarantee at least one attacker exists
        # Count current cave occupants + those we're sending this step
        attackers_next = w_in_cave + f_in_cave + send_count
        if attackers_next == 0 and dragon_hp > 3:
            # Send any remaining unassigned warriors
            for v in rem_w[send_count:]:
                assign(v, "cave")
            # Send any remaining unassigned farmers
            for v in rem_f:
                if id(v) not in assigned:
                    assign(v, "cave")
```

Wait, I have a bug - `spawns_this_step` is undefined. Let me fix that and also clean up the logic:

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

        # 1) Feed hungry villagers
        for v in eaters:
            assign(v, "eat")

        # 2) Surplus wheat (less conservative reserve for faster spawning)
        immediate_eat_cost = len(eaters)
        reserve = immediate_eat_cost + max(2, total_alive // 3)
        surplus = max(0, wheat - reserve)

        # 3) Spawn warriors aggressively
        all_free = f_free + w_free
        idx = 0
        spawned_w = 0
        spawned_f = 0

        while idx + 1 < len(all_free) and surplus >= 12 and spawned_w < 3:
            assign(all_free[idx], "spawn warrior")
            assign(all_free[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12
            spawned_w += 1
            if len(all_w) + spawned_w >= 7:
                break

        # Spawn farmers if population too low for economy
        while total_alive < 5 and idx + 1 < len(all_free) and surplus >= 10:
            assign(all_free[idx], "spawn farmer")
            assign(all_free[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10
            spawned_f += 1

        remaining = all_free[idx:]
        rem_w = sorted([v for v in remaining if v.role == "Warrior"],
                       key=lambda v: v.steps_since_meal)
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # 4) Send warriors to cave - aggressive early deployment
        target_cave = 4
        if dragon_hp <= 20:
            target_cave = 99
        elif dragon_hp <= 35:
            target_cave = 6

        deficit = max(0, target_cave - w_in_cave)

        if step <= 3:
            send_rate = 3
        elif step <= 6:
            send_rate = 2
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

        # 5) Farmers: farm or rush in endgame
        for v in rem_f:
            if id(v) in assigned:
                continue
            if dragon_hp <= 12:
                assign(v, "cave")
            elif dragon_hp <= 25 and v.steps_since_meal < 2:
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 6) Emergency: guarantee someone attacks
        attackers_after = w_in_cave + f_in_cave + send_count
        if attackers_after == 0 and dragon_hp > 3:
            for v in rem_w[send_count:]:
                assign(v, "cave")
            for v in rem_f:
                if id(v) not in assigned:
                    assign(v, "cave")
```