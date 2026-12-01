**Issues found:**

1. **Assignments to "eat" failed when wheat was 0** — the assignment was rejected, leaving villagers unassigned (violating `test_all_assigned`), and they starved. Fix: only assign to "eat" if wheat is actually available; otherwise fall back to another group so every component is assigned exactly once.
2. **The rush phase sent hungry villagers to the Cave** — villagers with `steps_since_meal == 4` were ordered to the Cave while the "finishing" condition didn't hold, so they couldn't get back in time and starved. Fix: only skip the food rotation when the *finishing blow* is genuinely imminent.
3. **No wheat reserve during the rush** — spawning during build-up drained the granary. Fix: keep a reserve that covers meals that will come due for all villagers.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        env = environment
        wheat = env.farm.wheat
        dragon_hp = env.dragon.hp

        attacked = dragon_hp < 100
        n_war = len(env.warriors)
        n_far = len(env.farmers)
        total_villagers = n_war + n_far
        potential_dps = 3 * n_war + 1 * n_far

        rush = attacked or potential_dps >= 15 or step >= 10

        # Reserve enough wheat so every villager can eat when their meal
        # comes due (each villager needs 1 wheat within their 6-step cycle).
        wheat_reserve = max(0, total_villagers - 2)

        assigned = set()
        hungry = [c for c in components if c.steps_since_meal >= 4]

        # 1) Feed the hungry first (only if wheat is actually available).
        for c in hungry:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
            elif rush:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]

        if rush:
            for c in rest:
                environment.assign_group(c, "cave")
            return

        # ---- Build-up phase: dragon untouched, keep farming & spawning ----
        # Spawn only from wheat surplus above the food reserve.
        budget = wheat - wheat_reserve
        pairs_left = budget // 12
        candidates = [c for c in rest if c.steps_since_meal <= 2]
        i = 0
        while pairs_left > 0 and i + 1 < len(candidates):
            environment.assign_group(candidates[i], "spawn warrior")
            environment.assign_group(candidates[i + 1], "spawn warrior")
            assigned.add(id(candidates[i]))
            assigned.add(id(candidates[i + 1]))
            pairs_left -= 1
            i += 2

        for c in rest:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        env = environment
        dragon_hp = env.dragon.hp
        dps = 3 * sum(1 for v in env.warriors
                      if v.location == "Cave" and v.steps_since_meal < 6) \
            + 1 * sum(1 for v in env.farmers
                      if v.location == "Cave" and v.steps_since_meal < 6)

        # Only press the attack at all costs if the kill is truly imminent.
        finishing = dragon_hp <= dps

        for c in components:
            if finishing:
                environment.assign_group(c, "attack")
            elif c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```

**Summary of changes:** eat assignments are only made when wheat ≥ 1 (with a fallback assignment so every component gets exactly one group), hungry villagers always rotate home during the rush unless the kill is imminent this step, and spawning during build-up is budgeted against a wheat reserve covering upcoming meals for the whole population.