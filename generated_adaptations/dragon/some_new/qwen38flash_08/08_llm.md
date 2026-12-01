

Looking at the issues:
1. **Optional constraint**: Need to spawn when < 5 villagers with enough wheat and 2+ free farmers
2. **Win time**: Need more aggressive spawning, faster deployment, and emergency measures

Key improvements:
- Spawn more aggressively (use all available farmer pairs, don't hoard farmers)
- Target 12+ warriors for sustained DPS
- Lower emergency threshold for sending farmers to cave
- Handle the "fewer than 5 villagers" optional constraint
- Prevent attack gaps (even a lone farmer attacking prevents 5HP regen)

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)
        dragon_hp = environment.dragon.hp

        # Count attackers currently in cave
        cave_attackers = sum(1 for w in environment.warriors if w.location == "Cave") + \
                         sum(1 for f in environment.farmers if f.location == "Cave")

        # 1. Must eat: s_m >= 4 (travel+eat before s_m hits 6)
        eaters = []
        remaining = []
        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
            else:
                remaining.append(c)
        for c in eaters:
            environment.assign_group(c, "eat")
        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # 2. Spawn warriors aggressively
        target_warriors = 12
        meal_reserve = total_villagers + 2
        avail_wheat = wheat - meal_reserve

        if avail_wheat >= 12 and len(farmers_here) >= 2:
            need_more = (total_villagers < 5) or (num_warriors < target_warriors)
            if need_more:
                # Keep at least 1 farmer if wheat stock is low, else use all for spawning
                min_farmers = 1 if avail_wheat < 24 else 0
                max_pairs = (len(farmers_here) - min_farmers) // 2
                actual_pairs = min(max_pairs, avail_wheat // 12)
                for i in range(actual_pairs):
                    environment.assign_group(farmers_here[0], "spawn warrior")
                    environment.assign_group(farmers_here[1], "spawn warrior")
                    farmers_here = farmers_here[2:]
                    avail_wheat -= 12

        # 3. Send warriors to cave: s_m <= 2 (arrive s_m <= 3, get >=1 attack before s_m=4 return)
        for c in warriors_here:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # 4. Endgame: if dragon is nearly dead, throw everyone in
        if dragon_hp <= 12 and len(farmers_here) >= 2:
            keep_farming = 0 if wheat > total_villagers else 1
            for i, c in enumerate(farmers_here):
                if i < keep_farming:
                    environment.assign_group(c, "farm")
                else:
                    environment.assign_group(c, "cave")
        elif cave_attackers == 0 and dragon_hp < 100 and len(farmers_here) >= 2:
            # Prevent regen: send 1 farmer to cave to ensure someone attacks
            environment.assign_group(farmers_here[0], "cave")
            farmers_here = farmers_here[1:]
            for c in farmers_here:
                environment.assign_group(c, "farm")
        else:
            for c in farmers_here:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                # Must leave now: travel(s_m=5) → arrive village → eat(s_m=0). Safe.
                environment.assign_group(c, "village")
            elif dragon_hp <= 8:
                # Emergency: everyone attacks regardless of hunger
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "attack")
```