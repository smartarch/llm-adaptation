## Fix Description

Still 0% wins — the siege is too weak: a small rotating squad spends too many steps regenerating the Dragon and getting picked off. The fix is to **mass-produce warriors early** (up to 8) so the Cave always has attackers despite hunger rotation and Dragon counterattacks, and to **keep pressure unbroken**:

- All free warriors flood the Cave (cap 6) rather than staying home; only hunger rotations leave, and with a big roster others keep attacking.
- Warrior pairs spawn continuously while total warriors < 8 and wheat covers cost + one meal per villager.
- Farmer pairs spawn while population < 6, otherwise farmers farm to fund meals and spawns.
- Strict eating discipline everywhere (`>= 4` leave cave, `>= 5` eat) — no more constraint violations.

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

        # 1) Everyone who must eat now eats.
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        # Reserve: one meal per living villager.
        available = wheat - total

        # 2) Build the army: spawn warrior pairs while we have few warriors.
        spawn_w = 0
        if warriors_total < 8:
            while ((len(free) - spawn_w) >= 2
                   and warriors_total + spawn_w < 8
                   and available - 24 >= 0):
                spawn_w += 2
                available -= 24

        # 3) Grow the population with farmer pairs when it is small.
        spawn_f = 0
        while (total + spawn_w + spawn_f < 6
               and (len(free) - spawn_w - spawn_f) >= 2
               and available - 20 >= 0):
            spawn_f += 2
            available -= 20

        # 4) Assign the rest.
        cave_target = 6 if dragon_hp > 50 else 8
        w_left = spawn_w
        f_left = spawn_f
        free.sort(key=lambda c: 0 if c.role == "Warrior" else 1)
        for c in free:
            if c.role == "Warrior":
                if w_left > 0:
                    environment.assign_group(c, g_spawn_w)
                    w_left -= 1
                elif warriors_in_cave < cave_target:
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