## Fix Description

The 0% win rate persists because my previous variants either starved the economy (all warriors attacking → no wheat → mass starvation) or under-attacked. Key math: the Dragon deals ~0.6 expected losses per attack step to the squad, so the squad must be continuously replenished — which requires a **farmer-heavy economy** (5 wheat/farmer/step) funding steady warrior spawns. Also crucial: the Dragon regenerates whenever *nobody* attacks, so even one attacker present prevents that; but to actually deal 100 damage within ~30 steps we need ~4 concurrent attackers (12 dmg/step) sustained.

Final design:

- **Cave**: leave for the Village at `steps_since_meal >= 4` (strict, no exceptions — fixes the required-constraint violations), otherwise attack.
- **Village**: eat at `>= 5`. Warriors join the Cave until it holds 4 attackers (5 when the Dragon is wounded); remaining warriors farm (2 wheat each). Farmers always farm.
- **Spawning**: warrior pairs whenever the cave squad or warrior roster is short and wheat covers cost + a one-meal-per-villager reserve; farmer pairs while the population is small, so the economy grows. This keeps a steady pipeline of replacements for the Dragon's counterattack victims.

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

        target_attackers = 4 if dragon_hp > 40 else 5

        # 1) Everyone who must eat now eats.
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        # Reserve: one meal per living villager.
        available = wheat - total

        # 2) Spawn warrior pairs to sustain the attack force.
        spawn_w = 0
        if warriors_in_cave < target_attackers or warriors_total < 2 * target_attackers:
            while (warriors_total + spawn_w < 10
                   and (len(free) - spawn_w) >= 2
                   and available - 24 >= 0):
                spawn_w += 2
                available -= 24

        # 3) Spawn farmer pairs to grow the economy.
        spawn_f = 0
        while (total + spawn_w + spawn_f < 8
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