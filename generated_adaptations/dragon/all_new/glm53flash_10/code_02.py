from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_cave(self, components, environment, group_ids, step: int):
        ids = {g: group_ids[i] for i, g in enumerate(group_ids)} if isinstance(group_ids, list) else {g: g for g in group_ids}
        # handle both list-of-names and list-of-ids forms
        name_to_id = {}
        for item in group_ids:
            name_to_id[item] = item
        # If group_ids are names, use them directly; if they are ids with names, map by name attribute if present
        def gid(name):
            if name in name_to_id:
                return name_to_id[name]
            for item in group_ids:
                n = getattr(item, "name", None)
                if n == name:
                    return item
            return name

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, gid("village"))
            else:
                environment.assign_group(c, gid("attack"))

    def assign_in_village(self, components, environment, group_ids, step: int):
        def gid(name):
            for item in group_ids:
                if item == name:
                    return item
                if getattr(item, "name", None) == name:
                    return item
            return name

        g_eat = gid("eat")
        g_cave = gid("cave")
        g_farm = gid("farm")
        g_spawn_w = gid("spawn warrior")
        g_spawn_f = gid("spawn farmer")

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        warriors_total = len(environment.warriors)
        farmers_total = len(environment.farmers)
        total = warriors_total + farmers_total

        target_attackers = 5 if dragon_hp <= 40 else 3

        spawn_w_used = 0
        spawn_f_used = 0

        # First pass: everyone who must eat eats.
        to_decide = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                to_decide.append(c)

        # Reserve wheat for meals of those not eating now (they will need to eat soon).
        # Conservative reserve: everyone alive needs ~1 wheat within a few steps.
        reserve = total - len(to_decide)  # those eating now consume already
        available = wheat - reserve

        for c in to_decide:
            if c.role == "Warrior":
                if warriors_in_cave < target_attackers:
                    environment.assign_group(c, g_cave)
                    warriors_in_cave += 1
                    continue
                # maybe spawn more warriors if surplus wheat
                if (spawn_w_used + 1) % 2 == 0 and available >= 12 + 5:
                    environment.assign_group(c, g_spawn_w)
                    spawn_w_used += 1
                    available -= 12
                elif available >= 12 + 12 and warriors_total < 8:
                    environment.assign_group(c, g_spawn_w)
                    spawn_w_used += 1
                    available -= 12
                    warriors_total += 1
                else:
                    environment.assign_group(c, g_farm)
            else:  # Farmer
                # Keep the workforce growing when wheat is plentiful
                if farmers_total < 4 and available >= 10 + 12 and (spawn_f_used + 1) % 2 == 0:
                    environment.assign_group(c, g_spawn_f)
                    spawn_f_used += 1
                    available -= 10
                    farmers_total += 1
                elif farmers_total < 4 and available >= 10 + 20:
                    environment.assign_group(c, g_spawn_f)
                    spawn_f_used += 1
                    available -= 10
                    farmers_total += 1
                else:
                    environment.assign_group(c, g_farm)