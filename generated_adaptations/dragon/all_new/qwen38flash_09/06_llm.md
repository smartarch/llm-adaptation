

Looking at the failures, the core issues are:
1. Not spawning enough warriors/farmers (too conservative thresholds)
2. Not enough sustained damage to dragon (warriors bouncing between village/cave too much)
3. Farmers going to cave instead of farming

The strategy needs to be much more aggressive: spawn constantly, keep warriors attacking, and ensure continuous coverage so the dragon never regenerates.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        total_wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        num_warriors = len(all_warriors)

        assignments = {}  # id -> group
        assigned_ids = set()

        # Categorize remaining villagers
        eat_list = []
        spawn_warrior_list = []
        spawn_farmer_list = []
        farm_list = []
        cave_list = []

        # Step 1: Who MUST eat (sm >= 4 means arrive at cave/village next step with sm=5)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                assigned_ids.add(id(c))

        remaining = [c for c in components if id(c) not in assigned_ids]
        farmers_avail = [c for c in remaining if c.role == "Farmer"]
        warriors_avail = [c for c in remaining if c.role == "Warrior"]

        # Step 2: Aggressive spawning
        # Reserve wheat for meals: total_villagers * 1 + some buffer
        meal_reserve = total_villagers
        available_for_spawn = total_wheat - meal_reserve

        do_spawn_warrior = False
        do_spawn_farmer = False

        if num_warriors == 0 and available_for_spawn >= 12:
            # Urgent: no warriors at all
            do_spawn_warrior = True
        elif num_warriors < 2 and available_for_spawn >= 12:
            do_spawn_warrior = True

        if total_villagers < 5 and available_for_spawn >= 10:
            do_spawn_farmer = True

        # Decide which spawn takes priority
        # Warriors are critical for damage output
        if do_spawn_warrior and len(farmers_avail) >= 3:
            # Use 2 farmers to spawn warrior (farmers are cheap material)
            sp = farmers_avail[:2]
            spawn_warrior_list = sp
            for c in sp:
                assigned_ids.add(id(c))
            farmers_avail = [c for c in farmers_avail if id(c) not in assigned_ids]
        elif do_spawn_farmer and len(farmers_avail) >= 3:
            sp = farmers_avail[:2]
            spawn_farmer_list = sp
            for c in sp:
                assigned_ids.add(id(c))
            farmers_avail = [c for c in farmers_avail if id(c) not in assigned_ids]

        # Step 3: Warriors in village → send to cave
        for c in warriors_avail:
            if id(c) not in assigned_ids:
                if c.hp > 1 and c.steps_since_meal <= 3:
                    cave_list.append(c)
                    assigned_ids.add(id(c))
                else:
                    eat_list.append(c)
                    assigned_ids.add(id(c))

        # Step 4: Remaining farmers → farm (NEVER send farmers to cave)
        for c in farmers_avail:
            if id(c) not in assigned_ids:
                farm_list.append(c)
                assigned_ids.add(id(c))

        # Safety net
        for c in components:
            if id(c) not in assigned_ids:
                farm_list.append(c)

        # Execute
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior_list:
            environment.assign_group(c, "spawn warrior")
        for c in spawn_farmer_list:
            environment.assign_group(c, "spawn farmer")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        attack = []
        go_village = []
        assigned_ids = set()

        for c in components:
            if c.steps_since_meal >= 4:
                # Must go eat; will arrive at village with sm=5, eat next step
                go_village.append(c)
                assigned_ids.add(id(c))
            elif c.hp <= 1:
                # Too fragile, likely to die
                go_village.append(c)
                assigned_ids.add(id(c))
            else:
                # Attack the dragon
                attack.append(c)
                assigned_ids.add(id(c))

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        # Safety
        for c in components:
            if id(c) not in assigned_ids:
                environment.assign_group(c, "attack")
```