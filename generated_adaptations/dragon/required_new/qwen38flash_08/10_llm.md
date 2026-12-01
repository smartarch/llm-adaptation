

Looking at the failures, the issues are:
1. **Eating constraint**: The `s_s_m >= 4` exception for dragon_hp in cave caused starvation
2. **Too passive**: Not enough warriors deployed to overcome dragon's 5 HP/step regen
3. **Spawn logic bugs**: Wheat checks, unassigned components

The core insight: Dragon regens 5 HP/step when NOT attacked. A single warrior (3 dmg) still causes net regen (-2). Need 2+ simultaneous attackers. A warrior cycle is: eat→move(1)→atk(1)→atk(2)→atk(3)→move-back(4)→eat(5). Only 3 attacks per 6-step cycle. With 6 warriors staggered: ~3 attackers any step = 9 DPS, net 4.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        total_warriors = len(all_warriors)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # --- Step 1: Mandatory eaters (NEVER override these) ---
        remaining = []
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
            else:
                remaining.append(c)

        if not remaining:
            return

        # --- Step 2: Endgame rush (dragon nearly dead) ---
        if dragon_hp <= 12:
            for c in remaining:
                if c.steps_since_meal <= 1:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "eat")
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # --- Step 3: Spawn warriors aggressively ---
        spawned_ids = set()
        can_spawn = (wheat >= 12 and total_warriors < 8 and step <= 18
                     and len(remaining) >= 2
                     and (warriors_in_cave >= 1 or step <= 3))
        if can_spawn:
            # Prefer warriors as spawn fodder (they produce less wheat)
            pool = warriors_rem + farmers_rem
            if len(pool) >= 2:
                c1, c2 = pool[0], pool[1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                spawned_ids.add(id(c1))
                spawned_ids.add(id(c2))
                warriors_rem = [c for c in warriors_rem if id(c) not in spawned_ids]
                farmers_rem = [c for c in farmers_rem if id(c) not in spawned_ids]

        # --- Step 4: Determine how many warriors to send to cave ---
        # Target simultaneous attackers in cave (need >1 to beat regen)
        if total_warriors <= 1:
            target = 1
        elif total_warriors <= 3:
            target = 2
        elif total_warriors <= 5:
            target = 3
        else:
            target = 4

        # Be more aggressive as dragon HP drops
        if dragon_hp <= 40 and total_warriors >= 4:
            target = max(target, 3)
        if dragon_hp <= 25 and total_warriors >= 3:
            target = max(target, 4)

        need = max(0, target - warriors_in_cave)

        # Send warriors with s_s_m <= 2 (arrive cave at s_s_m <= 3,
        # get at least 1-3 useful attack steps before must leave at s_s_m=4)
        sent = 0
        for w in warriors_rem:
            if sent < need and w.steps_since_meal <= 2:
                environment.assign_group(w, "cave")
                sent += 1
            elif w.steps_since_meal >= 3:
                # About to need food; eat to reset for full attack cycle next trip
                environment.assign_group(w, "eat")
            else:
                environment.assign_group(w, "farm")

        # --- Step 5: Farmers ---
        for f in farmers_rem:
            if dragon_hp <= 20 and f.steps_since_meal == 0:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        # In cave: if s_s_m >= 4 MUST go to village (arrive at 5, eat → no starving)
        # At s_s_m=5 staying means s_s_m=6 next step = starving. Never risk this.
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```