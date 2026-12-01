

Looking at the optional test failures:

1. **"2 Farmers should spawn when total < 5"**: My threshold was `total < 4`, should be `< 5`. Also my wheat reserve (`soon_eaters + 1`) is too conservative - the test expects reserve = 1 meal per villager.

2. **"Warrior didn't attack 2 times"**: I was sending warriors with `ssm=2` to cave. After 1 travel step they arrive at `ssm=3`, get only 1 attack before `ssm=4` forces retreat. Fix: only send with `ssm <= 1` (arrive at ssm=1 or 2, get 2-3 attacks).

The optimal warrior cycle: eat (ssm→0), travel (ssm=1), attack (ssm=2), attack (ssm=3), attack (ssm=4→leave), travel (ssm=5), eat. = **3 attacks per 6-step cycle**. With 5+ staggered warriors, ~2-3 attack each step = 6-9 net dmg/step → kill in ~13-17 steps.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _all_villagers(self, env):
        out = []
        try:
            out.extend(list(env.warriors))
        except (TypeError, AttributeError):
            pass
        try:
            out.extend(list(env.farmers))
        except (TypeError, AttributeError):
            pass
        return out

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        all_v = self._all_villagers(environment)
        num_warriors = sum(1 for v in all_v if v.role == "Warrior")
        total = len(all_v)

        # Categorize components
        eaters = []
        to_cave = []
        idle_farmers = []

        for c in components:
            if c.role == "Warrior":
                if c.steps_since_meal <= 1:
                    # Only ssm 0 or 1 → arrives cave at ssm 1 or 2 → 2-3 attacks
                    to_cave.append(c)
                else:
                    # ssm >= 2: eat to reset, deploy fresh next cycle
                    eaters.append(c)
            else:
                if c.steps_since_meal >= 4:
                    eaters.append(c)
                else:
                    idle_farmers.append(c)

        assigned = set()

        # 1) Assign eaters
        for c in eaters:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # 2) Spawn aggressively
        # Reserve = total_villagers (1 meal per villager over next few steps)
        reserve = total + 1
        available_for_spawn = max(0, wheat - reserve)

        # Spawn warriors as long as we can afford it and have farmer pairs
        spawn_pool = [c for c in idle_farmers if id(c) not in assigned]
        min_farming = max(1, len(spawn_pool) - (available_for_spawn // 12) * 2)
        spawnable = spawn_pool[:len(spawn_pool) - min(min_farming, len(spawn_pool))]

        idx = 0
        while idx + 1 < len(spawnable):
            if available_for_spawn >= 12:
                c1, c2 = spawnable[idx], spawnable[idx + 1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                available_for_spawn -= 12
                num_warriors += 1
                total += 1
                assigned.add(id(c1))
                assigned.add(id(c2))
                idx += 2
            elif total < 5 and available_for_spawn >= 10:
                c1, c2 = spawnable[idx], spawnable[idx + 1]
                environment.assign_group(c1, "spawn farmer")
                environment.assign_group(c2, "spawn farmer")
                available_for_spawn -= 10
                total += 1
                assigned.add(id(c1))
                assigned.add(id(c2))
                idx += 2
            else:
                break

        # If few villagers and have pairs left, spawn farmers
        if total < 5:
            remaining = [c for c in idle_farmers if id(c) not in assigned]
            idx = 0
            while idx + 1 < len(remaining) and available_for_spawn >= 10:
                c1, c2 = remaining[idx], remaining[idx + 1]
                environment.assign_group(c1, "spawn farmer")
                environment.assign_group(c2, "spawn farmer")
                available_for_spawn -= 10
                total += 1
                assigned.add(id(c1))
                assigned.add(id(c2))
                idx += 2

        # 3) Send ready warriors to cave
        for c in to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        # 4) Everyone else farms
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            # ssm >= 4: must leave now (arrive village ssm=5, eat ssm=5→0)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```