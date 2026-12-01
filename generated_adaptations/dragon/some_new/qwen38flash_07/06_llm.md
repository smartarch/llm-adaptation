

Looking at the failures, I see two main issues:

1. **Required constraint**: Warriors in the cave with `sc >= 4` were being forced to attack (my "keep someone attacking" override caused starvation).
2. **Win rate**: Poor warrior rotation and not spawning warriors fast enough.

**Strategy redesign:**
- **In Cave**: sc >= 4 → MUST go village (absolute rule, no exceptions). sc <= 3 → attack.
- **In Village**: Warriors eat at sc >= 1 (to get full 6-step cycle with 3 attack steps). Farmers eat at sc >= 4. Farmers farm otherwise.
- **Spawning**: Aggressively spawn warriors when wheat allows, especially when no warriors in cave.
- **Staggering**: Don't send all warriors to cave simultaneously — use the sc=1 rule naturally staggers them.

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

        # Get counts for context
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers

        # Categorize by role and urgency
        eaters = []
        warriors_ready = []  # warriors with sc=0, can go to cave immediately
        warriors_need_eat = []  # warriors with sc>=1, should eat then go cave
        farmers_list = []

        for c in components:
            if c.role == "Warrior":
                if c.steps_since_meal == 0:
                    warriors_ready.append(c)
                else:
                    warriors_need_eat.append(c)
            else:
                # Farmers
                if c.steps_since_meal >= 4:
                    eaters.append(c)
                else:
                    farmers_list.append(c)

        # Priority 1: Eaters must eat (farmers at sc>=4)
        for c in eaters:
            environment.assign_group(c, "eat")

        # Priority 2: Warriors need to eat before going to cave
        # A warrior at sc>=1 should eat now, then go cave at sc=0 next step
        # This gives full 3-attack-step cycles
        for c in warriors_need_eat:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
            else:
                # sc 1-3: eat to reset to 0 for optimal cycle
                environment.assign_group(c, "eat")

        # Priority 3: Warriors ready to go to cave (sc=0)
        cave_w_list = []
        for c in warriors_ready:
            cave_w_list.append(c)

        # Priority 4: Farmers - farm, spawn, or eat
        # Determine how many farmers we need farming for food sustainability
        # 1 farmer produces 5 wheat/step. Each villager eats ~1 wheat per 6 steps.
        # Need: farmers_farming * 5 >= total_villagers / 6 (roughly)
        # So need: farmers_farming >= total_villagers / 30
        min_farming = max(2, (total_villagers + 29) // 30)

        # Spawn logic: aggressively spawn warriors
        spawn_w_list = []
        if wheat >= 14:  # 12 for spawn + 2 reserve
            # Count how many farmers are available beyond minimum farming
            extra_farmers = [c for c in farmers_list]

            # Priority: if no warriors in cave and few total warriors, spawn warriors
            if total_warriors < 7 or warriors_in_cave == 0:
                # Use pairs of farmers to spawn warriors
                # Keep at least min_farming farmers for food
                farmers_available_for_spawn = max(0, len(extra_farmers) - min_farming)
                # But if very few warriors, use all farmers for spawning
                if warriors_in_cave == 0 and total_warriors == 0:
                    farmers_available_for_spawn = len(extra_farmers)
                    # Keep at least 2 if possible
                    if len(extra_farmers) > 2:
                        farmers_available_for_spawn -= 2

                num_spawn_pairs = min(
                    farmers_available_for_spawn // 2,
                    int(wheat // 12)
                )

                for i in range(num_spawn_pairs * 2):
                    if i < len(extra_farmers):
                        spawn_w_list.append(extra_farmers[i])

                # Remove spawned farmers from the farming pool
                farmers_list = extra_farmers[num_spawn_pairs * 2:]

        # Assign remaining farmers: farm or eat if wheat is low
        farm_count = 0
        for c in farmers_list:
            if farm_count < min_farming or wheat < 10:
                environment.assign_group(c, "farm")
                farm_count += 1
            elif dragon_hp <= 5:
                # Final push: send farmers to cave
                environment.assign_group(c, "cave")
            elif wheat >= 20:
                # Plenty of wheat, can send extra farmer to cave for 1 dmg
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
                farm_count += 1

        # Assign warriors to cave
        for c in cave_w_list:
            environment.assign_group(c, "cave")

        # Assign spawn warriors
        for c in spawn_w_list:
            environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # ABSOLUTE RULE: sc >= 4 MUST go to village. No exceptions.
        # Because travel takes 1 step: sc=4 + travel = sc=5, eat at sc=5 (just in time)
        # At sc=5: travel would make sc=6 = starve. Too late already.
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # sc 0-3: safe to attack. Dragon counter-attacks but we take the risk
                environment.assign_group(c, "attack")
```