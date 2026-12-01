## Fix Description

Root cause analysis: the Dragon hits *every* villager in the Cave for 1 damage with 40% probability each attack step, so a warrior (6 HP) survives only ~15 attack steps; plus 20% chance to eat one attacker per step. The squad bleeds out faster than my capped spawning replaced it, and each gap lets the Dragon regenerate. Fix:

- **Unlimited warrior spawning**: spawn warrior pairs every step the wheat allows (cost 24 + one meal per villager reserve). The army must outpace attrition.
- **Strong attack force**: keep 6 warriors attacking; extra warriors farm.
- **Never leave the Dragon unattacked**: if there are no warriors at all, send two farmers to attack (1 dmg each) just to stop regeneration while warriors spawn.
- **Economy**: farmers farm; spawn farmer pairs while population < 6 to grow income.
- **Strict hunger discipline** everywhere (`>= 4` leave Cave, `>= 5` eat) — required constraints stay satisfied.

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

        target_attackers = 6 if dragon_hp > 30 else 8

        # 1) Everyone who must eat now eats.
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        # Reserve: one meal per living villager.
        available = wheat - total

        # 2) Spawn warrior pairs relentlessly - attrition is high.
        spawn_w = 0
        while (warriors_total + spawn_w < 20
               and (len(free) - spawn_w) >= 2
               and available - 24 >= 0):
            spawn_w += 2
            available -= 24

        # 3) Spawn farmer pairs to grow the economy.
        spawn_f = 0
        while (total + spawn_w + spawn_f < 6
               and (len(free) - spawn_w - spawn_f) >= 2
               and available - 20 >= 0):
            spawn_f += 2
            available -= 20

        w_left = spawn_w
        f_left = spawn_f
        free.sort(key=lambda c: 0 if c.role == "Warrior" else 1)
        farmers_sent = 0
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
                elif warriors_total == 0 and warriors_in_cave < 2 and farmers_sent < 2:
                    # No warriors at all: keep pressure on the Dragon so it
                    # cannot regenerate while new warriors are spawned.
                    environment.assign_group(c, g_cave)
                    farmers_sent += 1
                else:
                    environment.assign_group(c, g_farm)
```