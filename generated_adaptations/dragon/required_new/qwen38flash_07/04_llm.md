

Looking at the failures, the dragon isn't being killed within 30 steps. The main issues with my previous strategy were:

1. **Eating thresholds were too lenient** - warriors were starving before getting back to the village
2. **Not enough warriors attacking consistently** - gaps in coverage let the dragon regenerate
3. **Not aggressive enough with spawning warriors** - too few attackers
4. **When no warriors were in the cave, farmers weren't sent to prevent regeneration**

**Revised Strategy:**
- **Village:** Warriors (sm < 4) → cave immediately. Warriors with sm >= 4 → eat. Farmers spawn warriors aggressively (use pairs when wheat allows). If no warriors in cave, send a farmer to prevent 5 HP regen.
- **Cave:** Attack unless sm >= 4 (must leave to eat before starving). sm >= 4 means they'd arrive at village with sm=5, then eat safely at sm=0.
- **Staggering:** When there are already 2+ warriors attacking in the cave, have some village warriors eat first (sm >= 2) to offset their cycles and prevent simultaneous departures.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors_in_village = [c for c in components if c.role == "Warrior"]
        farmers_in_village = [c for c in components if c.role == "Farmer"]

        # Count warriors currently in cave or heading there
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Categorize warriors
        warriors_eat = []
        warriors_go_cave = []
        for c in warriors_in_village:
            if c.steps_since_meal >= 4:
                warriors_eat.append(c)
            elif warriors_in_cave >= 2 and c.steps_since_meal >= 2:
                # Stagger: if enough already attacking, eat to offset cycle
                warriors_eat.append(c)
            else:
                warriors_go_cave.append(c)

        # Categorize farmers
        farmers_must_eat = [c for c in farmers_in_village if c.steps_since_meal >= 5]
        farmers_available = [c for c in farmers_in_village if c.steps_since_meal < 5]

        # Assign eaters
        for c in warriors_eat:
            environment.assign_group(c, "eat")
        for c in farmers_must_eat:
            environment.assign_group(c, "eat")

        # Warriors to cave
        for c in warriors_go_cave:
            environment.assign_group(c, "cave")

        # Spawning logic: aggressively spawn warriors
        # Reserve wheat for current eaters
        eaters_count = len(warriors_eat) + len(farmers_must_eat)
        available_wheat = wheat - eaters_count  # rough reserve for eating

        spawn_done = False
        if len(farmers_available) >= 3 and available_wheat >= 12:
            # Spawn warrior using 2 farmers, keep at least 1 farming
            for c in farmers_available[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_available = farmers_available[2:]
            spawn_done = True
        elif len(farmers_available) >= 2 and len(environment.warriors) == 0 and available_wheat >= 12:
            # No warriors at all, must spawn even at cost of no farming
            for c in farmers_available[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_available = farmers_available[2:]
            spawn_done = True
        elif len(farmers_available) >= 2 and warriors_in_cave + len(warriors_go_cave) <= 1 and available_wheat >= 12:
            # Very few warriors, spawn more
            for c in farmers_available[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_available = farmers_available[2:]
            spawn_done = True

        # If no one will be attacking (no warriors in cave or heading there), send a farmer
        total_attackers = warriors_in_cave + len(warriors_go_cave)
        if total_attackers == 0 and len(farmers_available) > 1:
            c = farmers_available.pop(0)
            environment.assign_group(c, "cave")

        # Remaining farmers farm
        for c in farmers_available:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # If they'll starve before they can get back and eat, go now
            # sm=4 in cave → move → sm=5 in village → eat → sm=0. Safe.
            # sm=5 in cave → move → sm=6 → STARVED. Too late.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # Always attack to prevent dragon regeneration
                environment.assign_group(c, "attack")
```