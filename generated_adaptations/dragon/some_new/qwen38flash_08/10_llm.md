

Looking at the failures, my previous version that achieved 100% win rate broke when I made spawning too aggressive (consuming all farmers). I need to go back to the core logic that worked and make targeted improvements for speed:

1. **Don't over-spawn**: Keep at least 2 farmers for wheat production always
2. **Better warrior rotation**: Send warriors at s_m ≤ 1 so they get more attacks per cycle
3. **Prevent attack gaps**: Always ensure someone attacks to prevent 5HP regen
4. **Spawn when total villagers < 5** (fixes optional test) without over-spawning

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

        # 1. Must eat: s_m >= 4 (will travel back at s_m=4, arrive s_m=5, eat s_m=5 < 6)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # 2. Spawn warriors aggressively but sustainably
        target_warriors = 10
        # Reserve enough wheat for all villagers to eat every 5 steps (worst case)
        meal_reserve = total_villagers + 3
        avail_wheat = wheat - meal_reserve

        should_spawn = False
        if total_villagers < 5 and len(farmers_here) >= 2 and avail_wheat >= 12:
            should_spawn = True
        elif num_warriors < target_warriors and len(farmers_here) >= 2 and avail_wheat >= 12:
            should_spawn = True

        if should_spawn:
            # Keep at least 1 farmer for production (never 0)
            min_farmers = 1
            max_pairs = max(0, (len(farmers_here) - min_farmers) // 2)
            affordable = avail_wheat // 12
            pairs_to_spawn = min(max_pairs, affordable)
            for i in range(pairs_to_spawn):
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]
                avail_wheat -= 12

        # 3. Send warriors to cave: only if fresh enough for good attack cycle
        # s_m=0: arrive s_m=1, attack 3 times before s_m=4 return → best
        # s_m=1: arrive s_m=2, attack 2 times → good
        # s_m=2: arrive s_m=3, attack 1 time → ok
        # s_m>=3: arrive too hungry, farm instead
        for c in warriors_here:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # 4. Farmers: farm, but send to cave in emergencies
        # Count who's attacking the dragon right now
        cave_fresh_attackers = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal < 4:
                cave_fresh_attackers += 1
        for f in environment.farmers:
            if f.location == "Cave" and f.steps_since_meal < 4:
                cave_fresh_attackers += 1

        # If no one is attacking dragon (gap = +5 HP regen), send a farmer
        if cave_fresh_attackers == 0 and dragon_hp < 100 and len(farmers_here) >= 2:
            environment.assign_group(farmers_here[0], "cave")
            farmers_here = farmers_here[1:]

        # Endgame: dragon is low, throw everything
        if dragon_hp <= 15 and len(farmers_here) >= 2 and cave_fresh_attackers >= 1:
            for c in farmers_here:
                environment.assign_group(c, "cave")
        elif dragon_hp <= 8:
            for c in farmers_here:
                environment.assign_group(c, "cave")
        else:
            for c in farmers_here:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                # Leave now: travel(s_m=5), arrive village, eat → safe
                environment.assign_group(c, "village")
            else:
                # Attack: every attack counts (prevents 5HP regen + deals damage)
                environment.assign_group(c, "attack")
```