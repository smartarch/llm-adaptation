## Fix Description

I'm switching to a maximally aggressive, simpler strategy — the previous caps and target-counters apparently throttled both the army and the pressure:

- **Everyone attacks**: every free warrior in the Village goes to the Cave (no cap), so damage is maximal and the Dragon never regenerates. Farmers farm to fund the economy.
- **Always spawn warrior pairs** whenever two free villagers exist and wheat covers the cost plus a one-meal-per-villager reserve (no artificial cap) — the army grows as fast as the economy allows, replacing losses from the Dragon's counterattacks.
- **Strict eating discipline**: cave villagers head home at `steps_since_meal >= 4`, villagers eat at `>= 5`. No exceptions, so the required constraint can never be violated.
- Farmer pairs also spawn when the population is small and wheat is ample.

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

        # 2) Spawn warrior pairs whenever possible - grow the army without limit.
        spawn_w = 0
        while ((len(free) - spawn_w) >= 2 and available - 24 >= 0):
            spawn_w += 2
            available -= 24

        # 3) Spawn farmer pairs when the population is small.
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
                else:
                    # Every free warrior attacks - maximal pressure.
                    environment.assign_group(c, g_cave)
            else:
                if f_left > 0:
                    environment.assign_group(c, g_spawn_f)
                    f_left -= 1
                else:
                    environment.assign_group(c, g_farm)
```