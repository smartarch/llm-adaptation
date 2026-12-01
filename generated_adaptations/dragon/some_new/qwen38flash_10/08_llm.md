

Looking at the seed=3 failure, the issue is that the strategy doesn't build up enough warriors fast enough to maintain continuous attack coverage. The dragon regenerates 5 HP/step when unattended, so any gap in attack coverage is very costly. I need to:

1. **Spawn warriors much more aggressively** - always target 6+ warriors
2. **Send warriors to cave faster** (2-3 per step) to build up attacking force
3. **Emergency mode** - if nobody is attacking, send everyone available
4. **Farmers contribute in late game** to close the gap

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

        # 1) Feed the hungry first
        for v in eaters:
            environment.assign_group(v, "eat")

        # 2) Compute surplus wheat
        reserve = max(total_alive, 1) + len(eaters)
        surplus = max(0, wheat - reserve)

        # 3) Spawn warriors aggressively - always if possible
        # Use farmer pairs first to preserve warrior pool for cave
        all_free = f_free + w_free
        free_count = len(all_free)

        spawn_w = 0
        spawn_f = 0
        idx = 0

        # Spawn up to 3 warriors per step if we have enough villagers and wheat
        while spawn_w < 3 and idx + 1 < len(all_free) and surplus >= 12:
            environment.assign_group(all_free[idx], "spawn warrior")
            environment.assign_group(all_free[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12
            spawn_w += 1

        # Spawn farmers to maintain population >= 4
        while len(all_f) + spawn_f < 4 and idx + 1 < len(all_free) and surplus >= 10:
            environment.assign_group(all_free[idx], "spawn farmer")
            environment.assign_group(all_free[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10
            spawn_f += 1

        # Keep at least one pair farming if possible (economic sustainability)
        remaining = all_free[idx:]
        rem_w = [v for v in remaining if v.role == "Warrior"]
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # Sort warriors: send least hungry to cave for maximum attack uptime
        rem_w.sort(key=lambda v: v.steps_since_meal)

        # 4) Decide how many warriors to send to cave
        # Target: enough cycling warriors to maintain >=2 attackers at all times
        # Need ~5-6 warriors cycling for sustained 2-3 attackers
        target_cave = 5

        # Endgame: everyone attacks
        if dragon_hp <= 25:
            target_cave = 99

        deficit = max(0, target_cave - w_in_cave)

        # Send rate: aggressive early, moderate during steady state
        if step <= 6:
            send_rate = 3  # rush warriors to cave ASAP
        elif deficit >= 4:
            send_rate = 3
        elif deficit >= 2:
            send_rate = 2
        else:
            send_rate = 1

        send_count = min(len(rem_w), deficit, send_rate)

        for i, v in enumerate(rem_w):
            if i < send_count:
                environment.assign_group(v, "cave")
            else:
                # Extra warriors farm (they still produce 2 wheat as farmers)
                environment.assign_group(v, "farm")

        # 5) Farmers: farm normally, rush in endgame
        for v in rem_f:
            if dragon_hp <= 12:
                environment.assign_group(v, "cave")
            elif dragon_hp <= 25 and v.steps_since_meal < 2:
                environment.assign_group(v, "cave")
            elif w_in_cave + f_in_cave == 0 and len(all_w) == 0:
                # No warriors left at all - send farmers as desperate attackers
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")

        # 6) Emergency: if nobody is/will be attacking, send everything
        attackers_now = w_in_cave + f_in_cave
        warriors_available = len(rem_w) - send_count + len(w_free)
        if attackers_now == 0 and (dragon_hp > 50 or step > 15):
            # Reassign: send all remaining warriors AND any non-eating farmers to cave
            for v in rem_w[send_count:]:
                environment.assign_group(v, "cave")
            for v in rem_f:
                if v not in eaters:
                    environment.assign_group(v, "cave")
```