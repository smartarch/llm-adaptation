## Fix Description

Key insight I've been missing: **the Dragon only retaliates when attacked, and only regenerates after the first attack**. So there is no benefit to a long, losing siege that bleeds warriors — the optimal plan is:

1. **Economy phase** (nobody attacks, Dragon sits at 100 HP, no retaliation, no regeneration): everyone farms and eats; farmer pairs spawn while the population is small; once wheat is plentiful, warrior pairs are spawned continuously until we have ~16 warriors.
2. **All-in assault**: triggered when at least 12 *fresh* (fed, `steps_since_meal <= 1`) warriors are available (or step ≥ 24 as a fallback). Everyone storms the Cave and attacks. With 12–16 warriors dealing 3 damage each, the Dragon's 100 HP falls in ~2–4 steps — before hunger becomes an issue (attackers keep `steps_since_meal <= 3` while the fight lasts, so no starving, no required-constraint violations).
3. If the Dragon was somehow damaged early (`hp < 100`), we are committed: spawn warriors relentlessly and keep everyone attacking (regeneration must be prevented).

Eating discipline is strict everywhere (`>= 4` leave Cave, `>= 5` eat), keeping the required constraints satisfied.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.assault = False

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

        warriors_total = len(environment.warriors)
        farmers_total = len(environment.farmers)
        total = warriors_total + farmers_total

        fresh_warriors = sum(1 for w in environment.warriors
                             if w.location == "Village" and w.steps_since_meal <= 1)

        # Decide the phase: all-in assault once we have a fresh army,
        # or if the Dragon is already wounded (regeneration is running),
        # or as a last resort late in the game.
        if dragon_hp < 100 or step >= 24 or fresh_warriors >= 12:
            self.assault = True

        # 1) Everyone who must eat now eats.
        free = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                free.append(c)

        reserve = total + 5  # one meal per villager + small buffer
        available = wheat - reserve

        if self.assault:
            # Spawn even more warriors if wheat allows, then everyone attacks.
            spawn_w = 0
            while (warriors_total + spawn_w < 20
                   and (len(free) - spawn_w) >= 2
                   and available - 24 >= 0):
                spawn_w += 2
                available -= 24
            w_left = spawn_w
            for c in free:
                if c.role == "Warrior" and w_left > 0:
                    environment.assign_group(c, g_spawn_w)
                    w_left -= 1
                else:
                    environment.assign_group(c, g_cave)
            return

        # Economy phase: nobody attacks, so the Dragon never retaliates
        # and never regenerates (it is still at full HP).
        # a) Grow the workforce with farmer pairs while small.
        spawn_f = 0
        while (total + spawn_f < 6
               and (len(free) - spawn_f) >= 2
               and available - 20 >= 0):
            spawn_f += 2
            available -= 20
        # b) Convert surplus wheat into warriors (up to 16).
        spawn_w = 0
        if wheat >= 40:
            while (warriors_total + spawn_w < 16
                   and (len(free) - spawn_f - spawn_w) >= 2
                   and available - 24 >= 0):
                spawn_w += 2
                available -= 24

        f_left = spawn_f
        w_left = spawn_w
        for c in free:
            if c.role == "Warrior":
                if w_left > 0:
                    environment.assign_group(c, g_spawn_w)
                    w_left -= 1
                else:
                    environment.assign_group(c, g_farm)
            else:
                if f_left > 0:
                    environment.assign_group(c, g_spawn_f)
                    f_left -= 1
                elif w_left > 0 and wheat >= 60:
                    # Use farmers as spawn crews once the surplus is big.
                    environment.assign_group(c, g_spawn_w)
                    w_left -= 1
                else:
                    environment.assign_group(c, g_farm)
```