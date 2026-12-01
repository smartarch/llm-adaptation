

Looking at the history, my original 100% win rate version worked well but was too conservative. The key issues are:
1. Warriors all leave cave simultaneously, creating attack gaps (5HP regen)
2. Need to stagger warrior deployment  
3. Must send warriors ASAP and keep them flowing to cave
4. When total_villagers < 5, spawn farmers if can't afford warriors (optional test)
5. Need to prevent zero-attacker states at all costs

I'll use s_m ≤ 1 for sending (prioritize freshness), add farmer spawning for optional tests, add emergency farmer deployment to prevent regen gaps, and be more aggressive about maintaining attacker flow.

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
        first_attack_happened = dragon_hp < 100

        # 1. Must eat: s_m >= 4
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]
        for c in eaters:
            environment.assign_group(c, "eat")
        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # Count potential attackers in cave (those who will be attacking)
        cave_attackers = sum(1 for c in environment.warriors + environment.farmers
                           if c.location == "Cave" and c.steps_since_meal < 4)

        # 2. Spawn warriors (or farmers if very few villagers)
        meal_reserve = total_villagers
        avail = max(0, wheat - meal_reserve)

        spawned = False
        if total_villagers < 5 and len(farmers_here) >= 2:
            # Try warrior first, fall back to farmer
            if avail >= 12:
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]
                spawned = True
            elif avail >= 10:
                environment.assign_group(farmers_here[0], "spawn farmer")
                environment.assign_group(farmers_here[1], "spawn farmer")
                farmers_here = farmers_here[2:]
                spawned = True

        if not spawned and num_warriors < 10 and avail >= 12 and len(farmers_here) >= 3:
            # Keep at least 1 farmer for wheat production
            max_pairs = (len(farmers_here) - 1) // 2
            affordable = avail // 12
            pairs = min(max_pairs, affordable)
            for i in range(pairs):
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]

        # 3. Send warriors to cave - prefer fresh warriors
        warriors_here.sort(key=lambda c: c.steps_since_meal)
        for c in warriors_here:
            if c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            elif cave_attackers == 0 and first_attack_happened:
                # Must prevent regen - send even hungry warrior
                environment.assign_group(c, "cave")
            elif cave_attackers == 0 and dragon_hp <= 10:
                # Endgame push
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # 4. Emergency: no attackers in cave and dragon alive after first hit → send farmer
        if cave_attackers == 0 and first_attack_happened and len(farmers_here) >= 2:
            environment.assign_group(farmers_here[0], "cave")
            farmers_here = farmers_here[1:]
        # Endgame: dragon very low, send everyone
        elif dragon_hp <= 8:
            for c in farmers_here:
                environment.assign_group(c, "cave")
            farmers_here = []

        # 5. Remaining farmers farm
        for c in farmers_here:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```