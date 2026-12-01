## Fix Description

Two key problems: (1) my "endgame push" kept hungry villagers in the Cave, violating the eating requirement — I've removed it; eating discipline is now strict everywhere (`steps_since_meal >= 4` → leave Cave; `>= 5` → eat). (2) To actually win within 30 steps, the damage output must be sustained: the Dragon regenerates 5 HP whenever unattacked, so there must *always* be attackers. I therefore grow the warrior population aggressively (up to 12), spawning a pair every time wheat exceeds the cost plus a one-meal-per-villager reserve, and keep the cave attack force topped up at 5. Farmers spawn pairs while population is below 5, otherwise farm.

```py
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

        # Fewer attackers needed to finish a wounded dragon.
        target_attackers = 4 if dragon_hp > 60 else 5

        # 1) Everyone who must eat now eats (strict, no exceptions).
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        # Reserve: one meal per living villager.
        available = wheat - total

        # 2) Spawn warriors in pairs to keep constant pressure on the Dragon.
        spawn_w = 0
        if warriors_in_cave < target_attackers or warriors_total < 5:
            while (warriors_total + spawn_w < 12
                   and (len(free) - spawn_w) >= 2
                   and available - 24 >= 0):
                spawn_w += 2
                available -= 24

        # 3) Spawn farmers in pairs when population is small and wheat is ample.
        spawn_f = 0
        while (total + spawn_w + spawn_f < 5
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
                elif warriors_in_cave < target_attackers:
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
```