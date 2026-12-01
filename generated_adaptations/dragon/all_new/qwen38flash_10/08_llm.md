

Looking at the failures, the key issues are:
1. Warriors aren't reaching/attacking the cave consistently
2. Gaps in attack allow dragon regen (+5/step) to outpace damage
3. Not enough warriors attacking simultaneously

My revised strategy:
- Warriors **NEVER** farm - they only eat or go to cave
- Aggressive warrior spawning (priority when possible)
- Warriors attack until `steps_since_meal >= 4`, then return
- Stagger warriors by spawning at the right time to create continuous attack coverage
- Farmers produce wheat and are the spawn material
- First attack as early as possible to start the damage race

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

        # Categorize village villagers
        must_eat = []
        warriors_ready = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 4:
                must_eat.append(c)
            elif c.role == "Warrior":
                warriors_ready.append(c)
            else:
                farmers.append(c)

        # Priority 1: Eat if necessary
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Collect remaining warriors and farmers after eating
        remaining_warriors = list(warriors_ready)
        remaining_farmers = list(farmers)

        # Priority 2: Spawn warriors aggressively
        # Need at least 2 warriors in cave for continuous coverage
        warriors_in_cave_count = sum(1 for w in all_warriors if w.location == "Cave")
        total_warr = len(all_warriors)

        # Spawn a warrior if we have spare villagers and wheat
        # Priority: spawn warrior if total warriors < 3
        spawn_priority = None
        if total_warr < 3 and len(remaining_farmers) >= 2 and wheat >= 12:
            # Check we can still feed everyone after spawning
            # After spawn: total_villagers stays same (2 villagers -> 1 new + 0 old... actually 2 villagers consumed, 1 new appears)
            # Net: -1 villager. Need at least 1 meal reserve per remaining villager + spawn cost
            min_reserve = max(total_villagers - 1, 1)
            if wheat >= 12 + min_reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
                spawn_priority = "warrior"
            elif len(remaining_farmers) >= 1 and len(remaining_warriors) >= 1:
                # Use 1 farmer + 1 warrior to spawn... but warrior should go to cave!
                # Only do this if warrior would just farm anyway (not ideal)
                pass

        # Spawn farmer if population < 5 and enough spare farmers
        elif total_villagers < 5 and len(remaining_farmers) >= 2 and wheat >= 10:
            min_reserve = max(total_villagers, 1)
            if wheat >= 10 + min_reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]
                spawn_priority = "farmer"

        # Also spawn warrior using farmers if no warriors exist at all
        if total_warr == 0 and len(remaining_farmers) >= 2 and wheat >= 12:
            min_reserve = max(total_villagers - 1, 1)
            if wheat >= 12 + min_reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]

        # Priority 3: All ready warriors go to cave
        for c in remaining_warriors:
            environment.assign_group(c, "cave")

        # Priority 4: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Must leave to eat before starving
            # At since=4, travel back (arrive village at since=5, eat immediately)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP - retreat to avoid dying to dragon splash
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise, ATTACK to prevent regen and deal damage
            else:
                environment.assign_group(c, "attack")
```