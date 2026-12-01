## Fix Description

The 0% win rate suggests warriors die/starve faster than I replace them, and the dragon regenerates during gaps. New approach:

- **Aggressive warrior production**: keep spawning warrior pairs (up to 8 total warriors) whenever two free villagers and wheat allow, so replacements are always available (the dragon eats ~4% of attackers per attack step).
- **Rotation with overlap**: cave warriors return to eat at `steps_since_meal >= 4`; with a pool of ~5 attackers, others keep attacking so the Dragon never regenerates.
- **Farmer spawning** when population < 5 and wheat is ample (per the hint), otherwise farmers farm.
- **Endgame push**: when the Dragon is low (≤ 34 HP), all warriors attack regardless of hunger — the game will end before starvation matters.
- Reserve is only one meal per villager (they eat at most once per 6 steps), not one meal per step, freeing wheat for spawns.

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

        dragon_hp = environment.dragon.hp
        for c in components:
            # Endgame: attack even if hungry, the game ends before starving.
            if dragon_hp <= 34:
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

        target_attackers = 5 if dragon_hp <= 50 else 4

        # 1) Everyone who must eat now eats.
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        # Reserve: one meal per villager (each eats at most once per 6 steps).
        available = wheat - total
        if dragon_hp <= 34:
            available = wheat  # endgame: spend everything on finishing the dragon

        # 2) Spawn warriors in pairs -- never let the attack stall.
        spawn_w = 0
        if warriors_in_cave == 0:
            max_w = 8
            min_reserve = 0  # desperate: keep attacking capability alive
        else:
            max_w = 8
            min_reserve = total
        while (warriors_total + spawn_w < max_w
               and (len(free) - spawn_w) >= 2
               and available - 24 >= min_reserve):
            spawn_w += 2
            available -= 24

        # 3) Spawn farmers in pairs when population is small and wheat is ample.
        spawn_f = 0
        while (total + spawn_w + spawn_f < 5
               and (len(free) - spawn_w - spawn_f) >= 2
               and available - 20 >= min_reserve):
            spawn_f += 2
            available -= 20

        w_left = spawn_w
        f_left = spawn_f
        # Order: warriors first (for cave / spawning), so they get priority.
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