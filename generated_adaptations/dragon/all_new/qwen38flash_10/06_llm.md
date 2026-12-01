

Looking at the failures, the core issues are:
1. Dragon never dies - warriors aren't reaching/attacking the cave consistently
2. Warriors sitting in village instead of attacking
3. Not spawning warriors when population drops
4. Gaps in attacking allow dragon regen to outpace damage

Key insights from analysis:
- With 1 warrior on a rotation cycle, dragon regen (5/step) exceeds our damage (3/step), making it impossible to win
- We need at least 2-3 warriors rotating with staggered timing to maintain continuous attack coverage
- Warriors must be prioritized to cave immediately; they should NOT farm
- Farmers should stay in village (farm + spawn warriors from excess)
- Attack cycle: arrive → attack(since=2,3,4) → go back(since=4) → arrive+eat → repeat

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
        warriors_in_cave = [w for w in all_warriors if w.location == "Cave"]
        warriors_in_village = [w for w in all_warriors if w.location == "Village"]

        # Categorize villagers in village
        must_eat = []
        warriors_to_cave = []
        farmers_available = []
        farmers_can_spawn = []

        for c in components:
            if c.steps_since_meal >= 4:
                must_eat.append(c)
            elif c.role == "Warrior":
                warriors_to_cave.append(c)
            else:
                farmers_available.append(c)
                farmers_can_spawn.append(c)

        # Priority 1: Eat if necessary
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Priority 2: Spawn warriors aggressively if we're short on warriors
        # or if total population is low
        spawned_warrior = False
        spawned_farmer = False
        remaining_farmers = list(farmers_available)

        # Need to spawn warriors if total warriors < 3 (need multiple for rotation)
        total_warriors = len(all_warriors)
        spawn_needed_warrior = (total_warriors < 3)
        spawn_needed_farmer = (total_villagers < 5)

        if spawn_needed_warrior and len(remaining_farmers) >= 2 and wheat >= 12:
            # Check we can still feed everyone after spawning
            # After spawn: total_villagers -1, need (total-1) meals reserve + 12 spawn cost
            reserve = max(total_villagers - 1, 1)
            if wheat >= 12 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
                spawned_warrior = True

        if not spawned_warrior and spawn_needed_farmer and len(remaining_farmers) >= 2 and wheat >= 10:
            reserve = max(total_villagers, 1)
            if wheat >= 10 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]
                spawned_farmer = True

        # Priority 3: Send ALL warriors to cave (they're the damage dealers)
        for c in warriors_to_cave:
            environment.assign_group(c, "cave")

        # Also send warriors that just ate back to cave
        for c in must_eat:
            if c.role == "Warrior":
                # They're eating this step, next step they go to cave
                pass  # Already assigned to eat

        # Priority 4: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Must leave to eat before starving (arrive village at since+1, eat there)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP - retreat to heal (avoid death)
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise, ATTACK the dragon to prevent regen
            else:
                environment.assign_group(c, "attack")
```