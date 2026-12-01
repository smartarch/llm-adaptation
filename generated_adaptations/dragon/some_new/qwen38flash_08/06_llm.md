

Looking at the failures, the main issues are:
1. Not spawning/deploying warriors fast enough
2. The attack rotation leaves gaps where dragon regenerates
3. Need more aggressive early game building

Key insights:
- Dragon regenerates 5 HP/step after first hit, so we MUST never have a gap in attacking
- A warrior cycle (eat→travel→attack×3→travel→eat) gives 3 attacks per 6 steps = 50% uptime
- Need ~8-10 warriors to sustain enough attackers
- Must send warriors to cave only when `steps_since_meal <= 2` (otherwise they arrive too hungry)
- Leave cave at `steps_since_meal >= 4` to arrive village safely at 5

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        num_warriors = len(environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        dragon_hp = environment.dragon.hp

        # Priority 1: Feed those about to starve (must eat at s_m >= 4)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # Priority 2: Spawn warriors aggressively
        # Reserve 1 meal per villager + buffer
        meal_reserve = total_villagers + 2
        available_wheat = wheat - meal_reserve
        spawned_this_step = 0

        # Target: at least 8 warriors for sustained attack
        while len(farmers_here) >= 2 and available_wheat >= 12 and num_warriors + spawned_this_step < 10:
            environment.assign_group(farmers_here[0], "spawn warrior")
            environment.assign_group(farmers_here[1], "spawn warrior")
            farmers_here = farmers_here[2:]
            available_wheat -= 12
            spawned_this_step += 1

        # If very few warriors and we have mixed pairs, use those too
        if num_warriors + spawned_this_step < 3 and available_wheat >= 12 and len(farmers_here) >= 1 and len(warriors_here) >= 1:
            environment.assign_group(farmers_here[0], "spawn warrior")
            environment.assign_group(warriors_here[0], "spawn warrior")
            farmers_here = farmers_here[1:]
            warriors_here = warriors_here[1:]
            available_wheat -= 12
            spawned_this_step += 1

        # Priority 3: Send warriors to cave (only if fresh enough)
        # s_m <= 2: arrive cave at s_m <= 3, can attack 1-2 more steps before leaving
        # s_m == 0: arrive at s_m=1, attack until s_m=4 = 3 attacks (best)
        # s_m == 1: arrive at s_m=2, attack until s_m=4 = 2 attacks
        # s_m == 2: arrive at s_m=3, attack until s_m=4 = 1 attack
        # s_m >= 3: arrive too hungry, keep in village
        for c in warriors_here:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                # Too hungry to send; farm (will need to eat soon)
                environment.assign_group(c, "farm")

        # Priority 4: Farmers stay to farm (produce wheat for future spawns/meals)
        for c in farmers_here:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Must return when s_m >= 4: travel (s_m=5), arrive village (s_m=5), eat (s_m=0). Safe.
        # At s_m = 5: travel → s_m = 6 → STARVES. Must NOT let this happen.
        must_return = [c for c in components if c.steps_since_meal >= 4]
        others = [c for c in components if c.steps_since_meal < 4]

        for c in must_return:
            environment.assign_group(c, "village")

        # Everyone else attacks! Never leave a gap (dragon regenerates if nobody attacks)
        for c in others:
            environment.assign_group(c, "attack")
```