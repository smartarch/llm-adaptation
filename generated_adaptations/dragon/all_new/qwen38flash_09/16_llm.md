

Looking at the failures, the core issue is that with low starting wheat (15), aggressive spawning drains wheat below what's needed for meals. The system rejects "eat" assignments when wheat is 0, causing villagers to starve and become unassigned.

Key fixes:
1. **Reserve wheat for meals**: calculate how many villagers will need to eat soon and only spend surplus on spawning
2. **Check wheat before "eat" assignment**: if wheat is 0, assign to "farm" instead (generate wheat)
3. **Prioritize eating/farming over spawning when wheat is low**
4. **Only spawn when wheat comfortably exceeds meal reserve + spawn cost**

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_total = n_warriors + n_farmers

        # Count how many villagers will need to eat soon (within ~3 steps)
        # These villagers are across ALL locations
        upcoming_meals = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 2:
                upcoming_meals += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 2:
                upcoming_meals += 1

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # Track wheat we've "committed" to spending
        wheat_committed = 0

        # 1) Eat: villagers at sm >= 4 must eat NOW, but only if wheat available
        # Villagers at sm=3 should also eat soon
        for c in components:
            if c.steps_since_meal >= 4:
                if wheat - wheat_committed > 0:
                    eat_list.append(c)
                    wheat_committed += 1
                    done_ids.add(id(c))
                else:
                    # Can't eat - assign to farm to generate wheat
                    farm_list.append(c)
                    done_ids.add(id(c))

        # Also eat sm=3 if wheat allows (prevents starving later)
        for c in components:
            if c.steps_since_meal == 3 and id(c) not in done_ids:
                if wheat - wheat_committed > upcoming_meals:
                    eat_list.append(c)
                    wheat_committed += 1
                    done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # 2) Farm: all remaining farmers stay and farm
        for c in farmers_rem:
            farm_list.append(c)
            done_ids.add(id(c))

        # 3) Calculate surplus wheat after eating, then decide on spawning
        # Wheat after eating: current - meals this step
        # Wheat after farming: + 5 per farmer farming
        est_wheat_after = wheat - wheat_committed + sum(5 for c in farm_list if c.role == "Farmer") + sum(2 for c in farm_list if c.role == "Warrior")

        # Surplus after keeping reserve for upcoming meals
        surplus = est_wheat_after - upcoming_meals - 2  # keep small buffer

        if surplus >= 12 and len([c for c in components if c.role == "Farmer"]) >= 3 and n_warriors < 6:
            # Spawn warrior using 2 farmers from farm list
            farmer_in_farm = [c for c in farm_list if c.role == "Farmer"]
            if len(farmer_in_farm) >= 3:  # leave at least 1 farming
                sp = farmer_in_farm[:2]
                spawn_warrior = sp
                for c in sp:
                    done_ids.add(id(c))
                    farm_list.remove(c)

        if not spawn_warrior and surplus >= 10 and n_total < 6:
            farmer_in_farm = [c for c in farm_list if c.role == "Farmer"]
            if len(farmer_in_farm) >= 3:
                sp = farmer_in_farm[:2]
                spawn_farmer = sp
                for c in sp:
                    done_ids.add(id(c))
                    farm_list.remove(c)

        # 4) Send warriors to cave (sm <= 3, hp >= 2)
        for c in warriors_rem:
            if c not in farm_list and id(c) not in done_ids:
                if c.hp >= 2 and c.steps_since_meal <= 3:
                    cave_list.append(c)
                    done_ids.add(id(c))
                else:
                    if wheat - wheat_committed > 0:
                        eat_list.append(c)
                        wheat_committed += 1
                    else:
                        farm_list.append(c)
                    done_ids.add(id(c))

        # Safety: any unassigned → farm
        for c in components:
            if id(c) not in done_ids:
                farm_list.append(c)

        # Execute
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior:
            environment.assign_group(c, "spawn warrior")
        for c in spawn_farmer:
            environment.assign_group(c, "spawn farmer")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        attack = []
        go_village = []
        done_ids = set()

        for c in components:
            if c.steps_since_meal >= 4:
                go_village.append(c)
                done_ids.add(id(c))
            elif c.hp <= 1:
                go_village.append(c)
                done_ids.add(id(c))
            elif c.role == "Farmer":
                go_village.append(c)
                done_ids.add(id(c))
            else:
                attack.append(c)
                done_ids.add(id(c))

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        for c in components:
            if id(c) not in done_ids:
                environment.assign_group(c, "attack")
```