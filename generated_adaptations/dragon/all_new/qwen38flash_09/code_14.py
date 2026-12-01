from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_total = n_warriors + n_farmers

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # 1) Eat: anyone at sm >= 4 must eat before they can travel further safely
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # 2) Spawn warrior aggressively whenever we have wheat and spare farmers
        # Cap warrior count at 6; need more warriors for sustained DPS vs regen
        did_spawn = False
        if (wheat >= 12 and len(farmers_rem) >= 2 and n_warriors < 6) or \
           (wheat >= 12 and len(farmers_rem) >= 2 and n_warriors == 0):
            spawn_warrior = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))
            did_spawn = True

        # 3) Spawn farmer if total villager count is too low (need economy base)
        if not did_spawn and wheat >= 10 and len(farmers_rem) >= 2 and n_total < 6:
            spawn_farmer = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_farmer:
                done_ids.add(id(c))
            did_spawn = True

        # 4) Send healthy warriors to cave if they won't starve en route
        # sm <= 3 means after travel sm <= 4, can still spend 1-2 steps attacking before going back
        for c in warriors_rem:
            if c.hp >= 2 and c.steps_since_meal <= 3:
                cave_list.append(c)
                done_ids.add(id(c))
            else:
                # Either too weak or about to starve - eat
                eat_list.append(c)
                done_ids.add(id(c))

        # 5) Remaining farmers farm (NEVER send farmers to cave - they die fast, do little dmg)
        for c in farmers_rem:
            if id(c) not in done_ids:
                farm_list.append(c)
                done_ids.add(id(c))

        # Safety: unassigned → farm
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
            # Must leave to eat before starving
            if c.steps_since_meal >= 4:
                go_village.append(c)
                done_ids.add(id(c))
            # Too weak - dragon counterattack will kill
            elif c.hp <= 1:
                go_village.append(c)
                done_ids.add(id(c))
            # Farmers shouldn't be in cave
            elif c.role == "Farmer":
                go_village.append(c)
                done_ids.add(id(c))
            # Healthy warriors attack
            else:
                attack.append(c)
                done_ids.add(id(c))

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        # Safety
        for c in components:
            if id(c) not in done_ids:
                environment.assign_group(c, "attack")