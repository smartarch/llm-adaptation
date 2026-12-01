

# Adaptation Strategy: Dragon Hunt

## Strategy Description

The key insight is that the Dragon regenerates 5 HP per step **only when nobody attacks**, so we must maintain continuous attack pressure. The main constraints are:
1. **Hunger**: Villagers must eat every 6 steps (food only in Village)
2. **Travel**: Moving between Village and Cave takes 1 step
3. **Wheat economy**: Must produce enough wheat to feed everyone AND spawn warriors

**Phase 1 - Early (build economy):** Keep most villagers farming to produce wheat. Spawn warriors aggressively (12 wheat + 2 villagers each). Only send warriors to cave once we have enough to maintain rotation.

**Phase 2 - Mid/Late (attack rotation):** Send warriors to cave in waves. In the cave, warriors attack until hunger forces them back. This creates a natural rotation where some attack while others travel/eat.

**Group assignment logic:**
- **Village:** Eat priority (ssm ≥ 4) → Send warriors to cave (ssm ≤ 2) → Spawn warriors (if wheat available, early game) → Farm (all others)
- **Cave:** Go back to village if ssm ≥ 3 (arrive village at ssm=4, eat next step) or if HP ≤ 1 → Everyone else attacks

This ensures villagers never starve while maintaining maximum attack pressure.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        eat_list = []
        cave_list = []
        farm_list = []
        spawn_list = []

        # Categorize villagers based on hunger and role
        for v in components:
            if v.steps_since_meal >= 4:
                # Must eat now or will starve soon
                eat_list.append(v)
            elif v.steps_since_meal <= 2 and v.role == "Warrior" and v.hp >= 2:
                # Ready warrior that can go to cave and still eat after a few attacks
                cave_list.append(v)
            else:
                # Farmers, or warriors not ready for cave trip
                farm_list.append(v)

        # Calculate available wheat after eating
        wheat = environment.farm.wheat
        num_eaters = len(eat_list)
        wheat_after_eat = wheat - num_eaters  # Reserve for eaters (1 wheat each)

        # Determine if we can spawn warriors
        # Need pairs of villagers and 12 wheat per warrior
        # Keep at least 2 farmers producing wheat at all times
        min_farmers = 2
        available_for_spawn = max(0, len(farm_list) - min_farmers)

        # Count current warriors and those in cave
        all_warriors = environment.warriors if environment.warriors else []
        num_warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")
        total_warriors = len(all_warriors)

        # Spawn warriors aggressively early, stop when we have enough attacking
        should_spawn = (
            step < 18
            and wheat_after_eat >= 12
            and available_for_spawn >= 2
            and num_warriors_in_cave < 5  # Aim for ~5 warriors in cave rotation
        )

        if should_spawn:
            # Spawn as many warrior pairs as wheat allows (leave 5 wheat buffer)
            max_spawn = max(0, (wheat_after_eat - 5) // 12)
            num_pairs = min(available_for_spawn // 2, max_spawn)
            for _ in range(num_pairs):
                spawn_list.append(farm_list.pop(0))
                spawn_list.append(farm_list.pop(0))

        # If we have excess farmers and dragon is low HP, send some to help
        dragon_hp = environment.dragon.hp if environment.dragon else 100
        if dragon_hp <= 20 and len(farm_list) > 4:
            for v in farm_list[:2]:
                if v.steps_since_meal <= 2:
                    cave_list.append(v)
            farm_list = [v for v in farm_list if v not in cave_list]

        # Assign all components to their groups (every component must be assigned)
        for v in components:
            if v in eat_list:
                environment.assign_group(v, "eat")
            elif v in cave_list:
                environment.assign_group(v, "cave")
            elif v in spawn_list:
                environment.assign_group(v, "spawn warrior")
            else:
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        dragon_hp = environment.dragon.hp if environment.dragon else 100

        for v in components:
            if v.steps_since_meal >= 3:
                # Leave cave now: arrive village at ssm=4, eat next step (safe)
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                # Very low HP, retreat to avoid being eaten (20% chance)
                # Can't heal but staying alive to farm is better than dying
                environment.assign_group(v, "village")
            else:
                # Attack the dragon! Everyone should attack if safe.
                environment.assign_group(v, "attack")
```