

Looking at the failures, my strategy was too conservative and didn't deploy warriors to the cave effectively. The Dragon wasn't being killed. Let me redesign with a much more aggressive approach:

**Strategy Redesign:**
1. **Aggressive spawning**: When fewer than 5-6 warriors exist and we can afford it, immediately spawn warriors using pairs of villagers
2. **Quick deployment**: Warriors in village immediately go to cave (they can farm on the way by just moving)
3. **Sustain rotation**: In cave, attack unless `steps_since_meal >= 4` (leave cave to avoid starving after travel)
4. **In village**: Eat when `steps_since_meal >= 4`, spawn warriors aggressively when we have 2+ farmers and wheat, otherwise farm
5. **Emergency**: Send farmers to cave when dragon is low HP and we're short on attackers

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
        num_farmers = len(environment.farmers)
        dragon_hp = environment.dragon.hp

        # Step 1: Anyone about to starve MUST eat
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # Step 2: Spawn warriors aggressively
        # Keep reserve of 1 wheat per villager for meals
        reserve = total_villagers + 1
        avail_wheat = wheat - reserve

        spawn_done = False
        # If we have < 6 warriors and can afford it, spawn
        if num_warriors < 6 and avail_wheat >= 12 and len(remaining) >= 2:
            # Prefer farmers for spawning (warriors are more valuable as attackers)
            if len(farmers_here) >= 2:
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]
                spawn_done = True
            elif len(warriors_here) >= 2 and num_warriors >= 4:
                # If we have plenty of warriors, can spare 2 to spawn
                environment.assign_group(warriors_here[0], "spawn warrior")
                environment.assign_group(warriors_here[1], "spawn warrior")
                warriors_here = warriors_here[2:]
                spawn_done = True
            elif len(farmers_here) >= 1 and len(warriors_here) >= 1 and num_warriors < 3:
                # Critical: no warriors, mix of 1+1
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(warriors_here[0], "spawn warrior")
                farmers_here = farmers_here[1:]
                warriors_here = warriors_here[1:]
                spawn_done = True

        # Also spawn if very few total villagers (< 5) with enough wheat
        if not spawn_done and total_villagers < 5 and avail_wheat >= 10 and len(farmers_here) >= 2:
            environment.assign_group(farmers_here[0], "spawn warrior")
            environment.assign_group(farmers_here[1], "spawn warrior")
            farmers_here = farmers_here[2:]
            spawn_done = True

        # Step 3: Warriors in village → send to cave (they deal 3 dmg)
        for c in warriors_here:
            environment.assign_group(c, "cave")

        # Step 4: Farmers → farm, unless emergency needs them in cave
        # Keep at least 1 farmer to produce wheat; send rest if dragon is low
        if len(farmers_here) > 1 and dragon_hp <= 30:
            # Emergency: send all but 1 farmer to cave
            environment.assign_group(farmers_here[0], "farm")
            for c in farmers_here[1:]:
                environment.assign_group(c, "cave")
        elif len(farmers_here) > 2 and dragon_hp <= 50 and num_warriors < 4:
            environment.assign_group(farmers_here[0], "farm")
            for c in farmers_here[1:]:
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
                # Must leave now: travel takes 1 step (s_m becomes 5),
                # arrive village next step and eat (still under 6)
                environment.assign_group(c, "village")
            else:
                # Attack! Even farmers contribute 1 damage
                environment.assign_group(c, "attack")
```