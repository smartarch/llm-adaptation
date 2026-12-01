

# Adaptation Strategy: Dragon Hunt

## Strategy Overview

The strategy uses a **wave-based attack system** with food cycling and aggressive warrior spawning:

1. **Food Priority**: Villagers with `steps_since_meal >= 4` must go eat (travel + eat before starving at 6).
2. **Warrior Cycling**: Warriors attack in the cave for ~3 steps, then travel back to eat (6-step cycle, ~50% uptime per warrior). With enough warriors naturally staggered by spawn timing, attack coverage remains high.
3. **Aggressive Spawning**: Early game focuses on converting farmers into warriors (12 wheat, 2 farmers per warrior) to build up damage output.
4. **Final Push**: If total available warrior damage ≥ Dragon HP, ALL warriors attack regardless of hunger.
5. **Farmer Role**: Farmers stay in village farming/spawning; they go to cave only if absolutely necessary (they deal only 1 damage).

The Dragon regenerates 5 HP/step only when *not* attacked, so minimizing gaps between attacks is critical. With ~10+ warriors cycling in overlapping groups, we achieve near-continuous attack coverage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        total_warriors = len(environment.warriors)
        total_villagers = len(environment.farmers) + total_warriors

        # Priority 1: Assign hungry villagers to eat (hunger >= 4)
        # This gives 1 step travel + 1 step eat, arriving at village at hunger 5 (< 6, no starvation)
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")

        # Remaining: villagers who can act productively (hunger < 4)
        remaining = [c for c in components if c.steps_since_meal < 4]
        if not remaining:
            return

        farmers_r = [c for c in remaining if c.role == "Farmer"]
        warriors_r = [c for c in remaining if c.role == "Warrior"]

        # Warriors in village should head to cave to attack
        for c in warriors_r:
            environment.assign_group(c, "cave")

        # Farmers: allocate between farming and spawning warriors
        # Need food buffer for all villagers
        food_buffer = max(4, total_villagers // 4)
        available_wheat = max(wheat - food_buffer, 0)

        # Aggressive warrior spawning in early-mid game
        if total_warriors < 10:
            max_spawns_by_wheat = available_wheat // 12
            # Need at least 2 farmers to farm for wheat production
            min_farming = min(2, len(farmers_r))
            max_spawns_by_farmers = max(0, (len(farmers_r) - min_farming)) // 2
            n_warrior_spawns = min(max_spawns_by_wheat, max_spawns_by_farmers)

            # In very early game (step < 10), be more aggressive if wheat allows
            if step < 10 and available_wheat >= 12 and len(farmers_r) >= 4:
                n_warrior_spawns = max(n_warrior_spawns, 1)
        else:
            # Late game: keep spawning warriors if wheat is abundant
            max_spawns_by_wheat = available_wheat // 12
            min_farming = min(2, len(farmers_r))
            max_spawns_by_farmers = max(0, (len(farmers_r) - min_farming)) // 2
            n_warrior_spawns = min(max_spawns_by_wheat, max_spawns_by_farmers)

        # Assign farmers: spawn first (pairs), rest farm
        spawn_assigned = 0
        for c in farmers_r:
            if spawn_assigned < n_warrior_spawns * 2:
                environment.assign_group(c, "spawn warrior")
                spawn_assigned += 1
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Calculate total potential damage from all warriors currently in cave
        warriors_in_cave = [c for c in components if c.role == "Warrior"]
        total_damage = sum(3 if c.role == "Warrior" else 1 for c in components)

        # Final push: if we can kill the Dragon this step, ALL attack regardless of hunger
        if total_damage >= dragon_hp:
            for c in components:
                environment.assign_group(c, "attack")
            return

        # Also check if adding warriors heading back would help (all-out assault when close)
        if dragon_hp <= 15 and len(warriors_in_cave) >= 3:
            for c in components:
                environment.assign_group(c, "attack")
            return

        # Normal operation
        for c in components:
            if c.role == "Farmer":
                # Farmers in cave are inefficient (1 dmg, fragile 4HP), send back
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                if c.steps_since_meal >= 4:
                    # Need to return for food: travel (h→5), then eat (h→0)
                    environment.assign_group(c, "village")
                else:
                    # Fresh enough to keep attacking
                    environment.assign_group(c, "attack")
```