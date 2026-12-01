

Looking at the failures, the Dragon isn't being killed. The food constraint tests pass now, which is good. The core issue is insufficient damage output.

**Analysis of the problem:**
- Warriors can attack 2-3 steps per 6-step cycle (eat → travel → attack → attack → travel → eat)
- With only 2-3 warriors cycling, there are gaps where Dragon regenerates 5 HP/step
- Need to spawn warriors aggressively AND minimize gaps in attack coverage
- Previous strategy was too conservative: kept too many warriors in village farming

**New aggressive strategy:**
- ALL warriors go to cave immediately (warriors farm poorly - only 2 wheat vs 5 for farmers)
- Aggressively spawn warriors using early wheat production
- In village: warriors go to cave unless they need to eat or are spawning; farmers farm
- In cave: attack unless steps_since_meal >= 4
- Stagger warrior deployment based on step%3 to maintain continuous attack coverage
- When dragon is low, dump everyone into cave

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Count current forces
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        total_warriors = sum(1 for w in environment.warriors)
        total_farmers = sum(1 for f in environment.farmers)

        # Separate components into eat-priority and available
        eat_list = []
        available = []
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
            else:
                available.append(c)

        # MUST eat
        for c in eat_list:
            environment.assign_group(c, "eat")

        if not available:
            return

        warriors_avail = [c for c in available if c.role == "Warrior"]
        farmers_avail = [c for c in available if c.role == "Farmer"]

        # Strategy: aggressively send warriors to cave, farmers farm/spawn
        # When dragon is low, send everything to cave

        if dragon_hp <= 15:
            # ENDGAME: dump everything into cave
            for w in warriors_avail:
                environment.assign_group(w, "cave")
            for f in farmers_avail:
                if f.steps_since_meal <= 3:
                    environment.assign_group(f, "cave")
                else:
                    environment.assign_group(f, "eat")
            return

        # Try to spawn warriors early and often
        # Use 2 villagers + 12 wheat to make a warrior
        spawned_this_step = False
        if wheat >= 12 and step < 20:
            # Prefer spawning with warriors (they're better attackers, 
            # but using them for 1 step to create another warrior is worth it)
            # Use farmers for spawning to keep warriors free
            if len(farmers_avail) >= 2:
                # Use 2 farmers to spawn warrior
                environment.assign_group(farmers_avail[0], "spawn warrior")
                environment.assign_group(farmers_avail[1], "spawn warrior")
                farmers_avail = farmers_avail[2:]
                spawned_this_step = True
            elif len(warriors_avail) >= 2 and warriors_in_cave >= 1:
                # Only use warriors to spawn if at least 1 is already in cave
                environment.assign_group(warriors_avail[0], "spawn warrior")
                environment.assign_group(warriors_avail[1], "spawn warrior")
                warriors_avail = warriors_avail[2:]
                spawned_this_step = True
            elif len(warriors_avail) >= 1 and len(farmers_avail) >= 1 and warriors_in_cave >= 1:
                environment.assign_group(warriors_avail[0], "spawn warrior")
                environment.assign_group(farmers_avail[0], "spawn warrior")
                warriors_avail = warriors_avail[1:]
                farmers_avail = farmers_avail[1:]
                spawned_this_step = True

        # Send all available warriors to cave (they're best as attackers)
        for w in warriors_avail:
            environment.assign_group(w, "cave")

        # Farmers: farm to produce wheat (5 wheat/step is our main economy)
        for f in farmers_avail:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # MUST leave cave at steps_since_meal >= 4
            # Travel takes 1 step → arrive village at steps=5 → can eat
            if c.steps_since_meal >= 4:
                environment.assign