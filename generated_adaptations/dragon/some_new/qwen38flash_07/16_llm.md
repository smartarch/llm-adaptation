

Looking at the failure analysis, the dragon isn't dying because warriors are cycling too slowly and not enough warriors are attacking. The key problems:

1. **Only 1 warrior sent per step** → massive gaps → dragon regenerates 5 HP/step during gaps
2. **Warriors synced** → they all eat/attack at the same time
3. **Not enough warriors** → need to spawn aggressively

**New strategy:**
- Send ALL warriors at sc 0-2 to cave immediately (arrive at sc 1-3, still get 1-3 attacks each)
- Warriors eat only at sc≥3 (arrive at sc=1 next trip, attack sc=1,2,3)
- Farmers farm at sc 0-2, eat at sc 3, mandatory eat at sc≥4
- Spawn warriors VERY aggressively from pairs of farmers when total warriors < 6
- In cave: sc≥4 leave (hard rule), sc≤3 always attack
- Send extra farmers to cave for 1 dmg each when many farmers available

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers
        cave_warriors = sum(1 for w in environment.warriors if w.location == "Cave")

        # Separate by role and sc
        must_eat = []
        warriors_0_2 = []  # go to cave
        warriors_3 = []    # eat
        farmers_0_2 = []
        farmers_3 = []

        for c in components:
            sc = c.steps_since_meal
            if sc >= 4:
                must_eat.append(c)
            elif c.role == "Warrior":
                if sc <= 2:
                    warriors_0_2.append(c)
                else:
                    warriors_3.append(c)
            else:
                if sc <= 2:
                    farmers_0_2.append(c)
                else:
                    farmers_3.append(c)

        # Mandatory eaters
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Warriors sc 3 eat to reset (sc=0 next step, go cave step after, arrive sc=1, 3 attacks)
        for c in warriors_3:
            environment.assign_group(c, "eat")

        # Warriors sc 0-2 go to cave
        for c in warriors_0_2:
            environment.assign_group(c, "cave")

        # Farmers sc 3 eat
        for c in farmers_3:
            environment.assign_group(c, "eat")

        # Farmers sc 0-2: spawn or farm
        farm_pool = list(farmers_0_2)
        spawn_pool = []

        # Aggressive spawning: when total_warriors < 6, spawn warrior pairs
        if total_warriors < 6 and wheat >= 12 and len(farm_pool) >= 4:
            # Keep 2 for farming, use rest for spawning in pairs
            surplus = len(farm_pool) - 2
            pairs_possible = surplus // 2
            wheat_pairs = int((wheat - max(5, total_villagers)) // 12)
            num_pairs = max(0, min(pairs_possible, wheat_pairs))
            for _ in range(num_pairs):
                spawn_pool.append(farm_pool.pop(0))
                spawn_pool.append(farm_pool.pop(0))

        # Farm remaining farmers
        for c in farm_pool:
            environment.assign_group(c, "farm")

        # Spawn warriors
        for c in spawn_pool:
            environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```