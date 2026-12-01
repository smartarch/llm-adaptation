

Looking at the failures, I need to:
1. Spawn warriors much more aggressively (the key issue causing seed=3 to fail)
2. Allow warriors with since=1 to still go to cave (they get 2 attacks: arrive at since=2, attack at 2,3, leave at 4)
3. Better manage the pipeline to ensure continuous attacks
4. The win rate issue is that dragon kills warriors faster than we can replace them

The core strategy: aggressively spawn warriors from farmers, keep a rotation of 3-4 warriors attacking, and ensure no gaps in attack coverage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
import abc


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        total_warr = len(all_warriors)

        # Categorize villagers
        urgent_eat = []
        should_eat = []
        warriors_ready = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 4:
                urgent_eat.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 1:
                warriors_ready.append(c)
            elif c.role == "Warrior":
                should_eat.append(c)
            else:
                farmers.append(c)

        # Priority 1: Must eat
        for c in urgent_eat:
            environment.assign_group(c, "eat")

        # Priority 2: Warriors that need to eat soon (since 2-3)
        for c in should_eat:
            environment.assign_group(c, "eat")

        remaining_farmers = list(farmers)

        # Priority 3: Spawn warriors VERY aggressively
        # If no warriors at all -> must spawn immediately using any 2 villagers
        if total_warr == 0:
            # Use any 2 villagers (prefer farmers, fall back to others)
            spawn_pool = remaining_farmers
            if len(spawn_pool) < 2:
                # Use urgent_eat or should_eat warriors too
                spawn_pool = list(remaining_farmers) + list(urgent_eat) + list(should_eat)
            if len(spawn_pool) >= 2 and wheat >= 12:
                for c in spawn_pool[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
            elif len(spawn_pool) >= 2 and wheat >= 10:
                # Can't spawn warrior, spawn farmer as backup
                for c in spawn_pool[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]

        # Spawn warriors if count is low (target 4+ for good rotation)
        elif total_warr < 4 and len(remaining_farmers) >= 2:
            reserve = max(total_villagers - 1, 1)
            if wheat >= 12 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]

        # Spawn farmer if population is small
        elif total_villagers < 6 and len(remaining_farmers) >= 2:
            reserve = max(total_villagers, 1)
            if wheat >= 10 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]

        # Priority 4: Send ready warriors to cave
        for c in warriors_ready:
            environment.assign_group(c, "cave")

        # Priority 5: Also send some warriors who just ate (from urgent_eat) - they'll be since=0 next step
        # They'll be caught next iteration. No action now.

        # Priority 6: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        # Count effective attackers to know if we need everyone attacking
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        attackers_count = 0
        for w in all_warriors:
            if w.location == "Cave" and w.hp > 1 and w.steps_since_meal < 4:
                attackers_count += 1
        for f in all_farmers:
            if f.location == "Cave" and f.hp > 1 and f.steps_since_meal < 4:
                attackers_count += 1

        for c in components:
            # Must leave at since >= 4 (arrive village since=5, eat immediately)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Low HP and not critical: retreat to survive
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise: attack to prevent regen
            else:
                environment.assign_group(c, "attack")
```