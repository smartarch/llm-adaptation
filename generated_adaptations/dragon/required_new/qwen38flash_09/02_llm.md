

## Strategy Description

This adaptation strategy focuses on three phases:

1. **Early Game (Spawning & Farming):** Prioritize spawning warriors using pairs of farmers while maintaining enough wheat production. Warriors are the key damage dealers (3 damage vs 1 for farmers).

2. **Mid Game (Attack Rotation):** Maintain continuous attack pressure by rotating warriors between the cave and village for feeding. Warriors leave the cave when `steps_since_meal >= 4` to arrive at village at step 5 (before starvation at 6). In the village, eating is mandatory at `steps_since_meal >= 5`.

3. **Late Game (All-in Attack):** When Dragon HP drops below 25, send all available healthy villagers to the cave to maximize damage and overcome the 5 HP/step regeneration as quickly as possible.

Key design decisions:
- **Cave departure threshold:** `steps_since_meal >= 4` ensures villagers arrive at village at step 5 and can eat before hitting the starvation threshold of 6.
- **Village eat threshold:** `steps_since_meal >= 5` is mandatory (at 5, skipping eating means starvation next step).
- **HP safety:** Villagers at HP ≤ 2 are recalled to village for food/recovery.
- **Spawn priority:** Warriors (12 wheat) are preferred over farmers (10 wheat) as they deal 3x more damage, but enough farmers must remain to produce wheat.
- **Farmers stay home** unless Dragon is critically low, since their 5 wheat/step production sustains the economy.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat

        # Count current warriors in cave
        cave_warriors = sum(1 for w in environment.warriors if w.location == "Cave")

        # Categorize villagers in the village
        must_eat = []       # Must eat this step
        go_to_cave = []     # Ready to go attack the dragon
        spawn_pool = []     # Can be used for spawning
        farm_pool = []      # Will farm for wheat

        for c in components:
            # Priority 1: Must eat (about to starve at step 6, or very low HP)
            if c.steps_since_meal >= 5 or c.hp <= 1:
                must_eat.append(c)
            # Priority 2: Low HP, need food to recover
            elif c.hp <= 2:
                must_eat.append(c)
            # Priority 3: Warriors ready to fight
            elif c.role == "Warrior" and c.steps_since_meal <= 3 and c.hp >= 3:
                go_to_cave.append(c)
            # Priority 4: Warriors not quite ready but close (will farm briefly)
            elif c.role == "Warrior":
                farm_pool.append(c)
            # Priority 5: Farmers go to spawn pool or farm
            elif c.role == "Farmer":
                if c.steps_since_meal <= 3 and c.hp >= 3:
                    spawn_pool.append(c)
                else:
                    farm_pool.append(c)

        # --- Assign eaters ---
        for c in must_eat:
            environment.assign_group(c, "eat")

        # --- Determine how many farmers we need ---
        total_villagers = len(environment.warriors) + len(environment.farmers)
        # Each villager needs ~1 wheat every 6 steps for eating
        # Each farmer produces 5 wheat/step
        num_farmers_needed = max(1, (total_villagers + 5) // 5 + 1)

        # --- Assign farmers to farm ---
        remaining_farm = list(farm_pool)
        farmers_farmed = 0
        for c in remaining_farm:
            if farmers_farmed < num_farmers_needed:
                environment.assign_group(c, "farm")
                farmers_farmed += 1
            else:
                break
        remaining_farm = remaining_farm[farmers_farmed:]

        # --- Spawning: prioritize warriors, use spawn_pool pairs ---
        # Spawn warriors as long as dragon is still far from dead
        if dragon_hp > 25 and wheat >= 12:
            while len(spawn_pool) >= 2 and wheat >= 12:
                c1 = spawn_pool.pop(0)
                c2 = spawn_pool.pop(0)
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                wheat -= 12

        # If dragon is nearly dead, don't spawn - just use everyone as attackers
        if dragon_hp <= 25:
            # Remaining spawn_pool goes to cave if healthy, else farm
            for c in spawn_pool:
                if c.steps_since_meal <= 3 and c.hp >= 3:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            for c in remaining_farm:
                if c.steps_since_meal <= 3 and c.hp >= 3:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
        else:
            # Extra spawn_pool: if we have pairs, spawn more farmers for economy
            while len(spawn_pool) >= 2 and wheat >= 10 and cave_warriors < 3:
                c1 = spawn_pool.pop(0)
                c2 = spawn_pool.pop(0)
                environment.assign_group(c1, "spawn farmer")
                environment.assign_group(c2, "spawn farmer")
                wheat -= 10

            # Remaining spawn_pool: send to cave if we need more attackers, else farm
            for c in spawn_pool:
                if cave_warriors < 4 and c.steps_since_meal <= 3 and c.hp >= 3:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")

            # Remaining farm_pool: farm
            for c in remaining_farm:
                environment.assign_group(c, "farm")

        # --- Warriors ready for cave ---
        for c in go_to_cave:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp

        must_leave = []   # Go back to village (eat/recover)
        attackers = []    # Continue attacking

        for c in components:
            # Must leave if about to starve or critically hurt
            if c.steps_since_meal >= 4 or c.hp <= 2:
                must_leave.append(c)
            # If dragon is nearly dead, even slightly hungry/weak villagers stay
            elif dragon_hp <= 15 and c.hp >= 2 and c.steps_since_meal <= 5:
                attackers.append(c)
            # Normal attack
            else:
                attackers.append(c)

        # Send vulnerable villagers back to village to eat and recover
        for c in must_leave:
            environment.assign_group(c, "village")

        # Everyone else attacks the dragon
        for c in attackers:
            environment.assign_group(c, "attack")
```