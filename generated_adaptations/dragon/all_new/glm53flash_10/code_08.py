from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_cave(self, components, environment, group_ids, step: int):
        def gid(name):
            for item in group_ids:
                if item == name:
                    return item
                if getattr(item, "name", None) == name:
                    return item
            return name

        dragon_hp = environment.dragon.hp
        push = dragon_hp <= 40 or step >= 24
        for c in components:
            if push:
                environment.assign_group(c, gid("attack"))
            elif c.steps_since_meal >= 4:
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

        push = dragon_hp <= 40 or step >= 24

        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        if push:
            for c in free:
                environment.assign_group(c, g_cave)
            return

        reserve = total
        available = wheat - reserve

        # Spawn warriors in pairs whenever possible.
        spawn_w = 0
        if warriors_in_cave < 5 or warriors_total < 4:
            while (warriors_total + spawn_w < 10
                   and (len(free) - spawn_w) >= 2
                   and available - 24 >= 0):
                spawn_w += 2
                available -= 24

        # Spawn farmers in pairs when population is small and wheat is ample.
        spawn_f = 0
        while (total + spawn_w + spawn_f < 6
               and (len(free) - spawn_w - spawn_f) >= 2
               and available - 20 >= 0):
            spawn_f += 2
            available -= 20

        w_left = spawn_w
        f_left = spawn_f
        free.sort(key=lambda c: 0 if c.role == "Warrior" else 1)
        for c in free:
            if c.role == "Warrior":
                if w_left > 0:
                    environment.assign_group(c, g_spawn_w)
                    w_left -= 1
                elif warriors_in_cave < 5:
                    environment.assign_group(c, g_cave)
                    warriors_in_cave += 1
                else:
                    environment.assign_group(c, g_farm)
            else:
                if f_left > 0:
                    environment.assign_group(c, g_spawn_f)
                    f_left -= 1
                else:
                    environment.assign_group(c, g_farm)