

Looking at the failures, I need to fix several issues:

1. **Starvation in cave**: `steps_since_meal >= 5` threshold is too late. Must send villagers back at `s_m >= 4` since travel takes 1 step (arriving at s_m=5, eat at s_m=5 → safe within 6).
2. **Dragon never killed**: Strategy isn't aggressive enough with warrior spawning/deployment. Need to stagger warrior deployment (send 1-2 per step, not all at once) for continuous DPS.
3. **Spawning too conservative**: Need to spawn earlier and more aggressively, especially when population < 5 or no warriors exist.

The cycle for each warrior is: eat(s_m=0) → travel(1) → atk(2) → atk(3) → atk(4→leave) → travel(5) → eat(5→0). That's 3 attack steps per 6-step cycle (50% uptime). Staggering 2 warriors per group gives ~6 DPS vs 5 regen threshold.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for v in components:
            # s_m=4 in cave: must leave now. Travel→arrive s_m=5→eat. 
            # 5 steps without food < 6, so safe.
            if v.steps_since_meal >= 4 or v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        alive_warriors = [w for w in environment.warriors if w.hp > 0]
        alive_farmers = [f for f in environment.farmers if f.hp > 0]
        total_alive = len(alive_warriors) + len(alive_farmers)
        w_in_cave = sum(1 for w in alive_warriors if w.location == "Cave")
        f_in_cave = sum(1 for f in alive_farmers if f.location == "Cave")

        # --- Categorize village villagers ---
        eaters = []
        warriors_free = []
        farmers_free = []
        for v in components:
            if v.steps_since_meal >= 4:
                eaters.append(v)
            elif v.role == "Warrior":
                warriors_free.append(v)
            else:
                farmers_free.append(v)

        # --- 1) Feed ---
        for v in eaters:
            environment.assign_group(v, "eat")

        # --- 2) Spawning ---
        # Reserve: 1 wheat per villager for meals
        reserve = max(total_alive, 1)
        # Wheat spent on eating this step
        eat_cost = len(eaters)
        surplus = max(0, wheat - eat_cost - reserve)

        spawn_w = 0
        spawn_f = 0

        all_free_count = len(farmers_free) + len(warriors_free)

        # Spawn warriors aggressively when few warriors
        if len(alive_warriors) < 6 and all_free_count >= 2 and surplus >= 12:
            spawn_w = 1
            surplus_after_w = surplus - 12
            # Try second pair if still short
            if len(alive_warriors) < 4 and all_free_count >= 4 and surplus_after_w >= 12:
                spawn_w = 2
                surplus_after_w -= 12
            # Check farmer spawn
            if total_alive < 6 and all_free_count >= 2 * (spawn_w + 1):
                if surplus_after_w >= 10:
                    spawn_f = 1
        elif total_alive < 5 and all_free_count >= 2 and surplus >= 10:
            spawn_f = 1

        # Build spawn pool: farmers first (preserve warriors), then warriors
        spawn_order = farmers_free + warriors_free
        sp = 0
        for _ in range(spawn_w):
            if sp + 1 < len(spawn_order):
                environment.assign_group(spawn_order[sp], "spawn warrior")
                environment.assign_group(spawn_order[sp + 1], "spawn warrior")
                sp += 2
        for _ in range(spawn_f):
            if sp + 1 < len(spawn_order):
                environment.assign_group(spawn_order[sp], "spawn farmer")
                environment.assign_group(spawn_order[sp + 1], "spawn farmer")
                sp += 2

        remaining = spawn_order[sp:]
        rem_w = [v for v in remaining if v.role == "Warrior"]
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # Sort warriors: least hungry first (better attack uptime in cave)
        rem_w.sort(key=lambda v: v.steps_since_meal)

        # --- 3) Send warriors to cave (staggered) ---
        # Target: ~4-5 in cave eventually, but stagger deployment
        # with only 1-2 sent per step to create natural rotation
        if w_in_cave < 2:
            max_send = min(len(rem_w), 2)
        elif w_in_cave < 4:
            max_send = min(len(rem_w), 1)
        else:
            max_send = min(len(rem_w), 0)

        # Endgame: send all warriors, then farmers
        if dragon_hp <= 25:
            max_send = len(rem_w)
        elif dragon_hp <= 40:
            max_send = min(len(rem_w), 3)

        to_send = min(len(rem_w), max_send)

        for i, v in enumerate(rem_w):
            if i < to_send:
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")

        # --- 4) Farmers: farm normally, rush cave in endgame ---
        for v in rem_f:
            if dragon_hp <= 12 and v.steps_since_meal < 3:
                environment.assign_group(v, "cave")
            elif dragon_hp <= 5:
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")
```