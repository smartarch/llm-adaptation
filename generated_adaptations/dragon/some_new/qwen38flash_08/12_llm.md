

Looking at the issue carefully: the `meal_reserve = total_villagers + 3` is too conservative and blocks spawning. Also, my `cave_fresh_attackers` logic and endgame checks are interfering. Let me go back to the simple version that got 100% win rate, with a slightly lower reserve to also fix optional tests.

Key fixes:
1. Lower meal reserve to just `total_villagers` (1 meal per villager)
2. Remove complex emergency checks that interfere
3. Always spawn aggressively when possible
4. Keep the simple warrior-to-cave pipeline that worked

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

        # 1. Must eat: s_m >= 4 (leave/eat before starvation at s_m=6)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # 2. Spawn warriors aggressively
        # Reserve just 1 meal per villager
        meal_reserve = total_villagers
        avail_wheat = wheat - meal_reserve

        need_more_warriors = num_warriors < 10
        few_villagers = total_villagers < 5
        can_spawn = (need_more_warriors or few_villagers) and avail_wheat >= 12 and len(farmers_here) >= 2

        if can_spawn:
            # Use pairs of farmers to spawn warriors
            min_farmers_keep = 1
            max_pairs = max(0, (len(farmers_here) - min_farmers_keep) // 2)
            affordable = avail_wheat // 12
            pairs = min(max_pairs, affordable)
            for i in range(pairs):
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]

        # 3. Send warriors to cave if fresh enough
        # s_m=0: arrive s_m=1, attack 3 steps before leaving at s_m=4
        # s_m=1: arrive s_m=2, attack 2 steps
        # s_m=2: arrive s_m=3, attack 1 step
        for c in warriors_here:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # 4. Everyone else farms
        for c in farmers_here:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            if c.steps_since_meal >= 4:
                # Must return to village to eat before starving
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```