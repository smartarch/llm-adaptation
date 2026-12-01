

Looking at the failures, I need to address:

1. **Dragon not dying in time** - not aggressive enough with spawning/deploying warriors
2. **Need to spawn more aggressively when < 5 villagers** (optional hint)
3. **Farmers shouldn't go to cave** unless dragon is nearly dead
4. **Warriors must go to cave when they can** (don't over-constrain s_m threshold)
5. **Spawn warriors immediately when none exist**

The core issue is net damage: with few warriors, the dragon regens faster than we damage. Need to rapidly build 4+ warriors attacking every step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Sort all by hunger (most urgent first)
        remaining = sorted(components, key=lambda c: -c.steps_since_meal)
        assigned_ids = set()

        # --- PRIORITY 1: EAT (s_m >= 3) ---
        for c in remaining:
            if c.steps_since_meal >= 3 and wheat > 0:
                environment.assign_group(c, "eat")
                assigned_ids.add(id(c))
                wheat -= 1
        remaining = [c for c in remaining if id(c) not in assigned_ids]

        if not remaining:
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # --- PRIORITY 2: SPAWN ---
        spawned_ids = set()
        # Reserve 1 wheat per villager for next-step meals
        reserve = total_villagers
        spare_wheat = max(0, wheat - reserve)

        # Aggressive warrior spawning: try every step if possible
        # Need pairs of villagers + 12 wheat per warrior
        if spare_wheat >= 12 and len(remaining) >= 2:
            # Prefer using farmers for spawning, but warriors can too if desperate
            # Always keep at least 1-2 farmers actively farming
            min_farmers_to_keep_farming = 1
            available_farmers_for_spawn = max(0, len(farmers_rem) - min_farmers_to_keep_farming)

            # Decide what to spawn
            spawn_target = None
            if total_warriors < 8:
                spawn_target = "spawn warrior"
                cost = 12
            elif total_villagers < 5:
                spawn_target = "spawn farmer"
                cost = 10

            if spawn_target and spare_wheat >= cost:
                # Gather pairs from available villagers
                # Prefer farmers for spawn pool (warriors are better attacking/farming)
                pool = []
                for c in farmers_rem:
                    pool.append(c)
                for c in warriors_rem:
                    pool.append(c)

                # Only use enough for one spawn (keep others for other tasks)
                num_spawn = 1
                # If very few warriors and lots of spare wheat, try 2
                if total_warriors <= 1 and len(pool) >= 4 and spare_wheat >= cost * 2:
                    num_spawn = 2

                for i in range(min(num_spawn * 2, len(pool))):
                    environment.assign_group(pool[i], spawn_target)
                    spawned_ids.add(id(pool[i]))
                    wheat -= cost

        # If < 5 villagers and didn't spawn a warrior, try spawning a farmer
        if total_villagers < 5 and not spawned_ids:
            pool = [c for c in remaining if id(c) not in spawned_ids]
            if len(pool) >= 2 and spare_wheat >= 10:
                for i in range(2):
                    environment.assign_group(pool[i], "spawn farmer")
                    spawned_ids.add(id(pool[i]))
                    wheat -= 10

        remaining = [c for c in remaining if id(c) not in spawned_ids]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # --- PRIORITY 3: SEND WARRIORS TO CAVE ---
        # s_m=0: full 3-attack window, s_m=1: 2 attacks, s_m=2: 1 attack
        # All worthwhile if dragon is alive and we need coverage
        for c in warriors_rem:
            if dragon_hp > 0 and c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # --- PRIORITY 4: FARMERS ---
        # Farmers mostly farm; only go to cave if dragon is about to die
        for c in farmers_rem:
            if dragon_hp <= 2 and dragon_hp > 0 and c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                # Must leave NOW: arrive village at s_m=5, eat immediately
                # At s_m=5 in cave would arrive at s_m=6 = starved
                environment.assign_group(c, "village")
            elif dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```