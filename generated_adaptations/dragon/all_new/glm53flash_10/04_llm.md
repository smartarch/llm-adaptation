## Fix Description

Main problems: my spawn-pairing logic was broken (odd counters prevented spawns), so warriors died out and nobody attacked — hence 0% win rate. New logic:

1. **Eat first** (`steps_since_meal >= 5`).
2. **Spawn warriors in pairs** whenever we have no/few warriors in the Cave and wheat allows it (keeping a 1-meal reserve per villager) — this ensures the attack never stalls and the Dragon never regenerates.
3. **Spawn farmers in pairs** when the total population is below 5 and wheat is plentiful (per the hint).
4. **Warriors go to the Cave** until the attack force reaches its target (3, raised to 5 to finish the Dragon), otherwise farm.
5. **Farmers farm**, growing wheat for food and spawns.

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

        target_attackers = 5 if dragon_hp <= 40 else 3

        # 1) Must-eat people eat.
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        # Reserve: 1 meal per villager not currently eating.
        available = wheat - (total - len(free))

        # 2) Spawn warriors in pairs first — the attack must not stall.
        spawn_w = 0
        while (len(free) - spawn_w) >= 2 and warriors_in_cave + spawn_w < target_attackers \
                and available >= 12 + total:
            spawn_w += 2
            available -= 24
        if spawn_w == 0 and warriors_total == 0:
            # Desperate: spawn warriors even with a tighter reserve.
            while (len(free) - spawn_w) >= 2 and available >= 12 and spawn_w < 4:
                spawn_w += 2
                available -= 24

        # 3) Spawn farmers in pairs when population is small and wheat is ample.
        spawn_f = 0
        while total + spawn_w + spawn_f < 5 and (len(free) - spawn_w - spawn_f) >= 2 \
                and available >= 10 + total:
            spawn_f += 2
            available -= 20

        w_left = spawn_w
        f_left = spawn_f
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