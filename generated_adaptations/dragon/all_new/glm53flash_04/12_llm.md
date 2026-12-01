Two fixes: (1) the wheat reserve now counts **all** villagers anywhere whose hunger clock is at 3+ (and Cave villagers at 2+, since they'll arrive home hungry), so spawning can no longer eat into the food needed for imminent meals; (2) warriors with slightly lower HP still go to the Cave, so more attackers are active.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        assigned = set()

        def put(c, group):
            if c not in assigned:
                assigned.add(c)
                environment.assign_group(c, group)

        wheat = environment.farm.wheat
        all_villagers = list(environment.warriors) + list(environment.farmers)
        total_warriors = len(environment.warriors)

        # 1. Hungry villagers eat first (leave slack before starving at 6).
        for c in components:
            if c.steps_since_meal >= 4 and wheat >= 1:
                put(c, "eat")
                wheat -= 1

        # 2. Send healthy warriors to the Cave (continuous damage).
        for c in components:
            if c in assigned:
                continue
            if c.role == "Warrior" and c.hp >= 3 and c.steps_since_meal <= 3:
                put(c, "cave")

        # 3. Spawn new villagers from surplus wheat (Warriors first).
        #    Reserve must cover every villager who will need a meal soon:
        #    - ssm >= 3 anywhere (due within ~2 steps),
        #    - ssm >= 2 in the Cave (they travel home and then eat).
        reserve = 0
        for v in all_villagers:
            if v.steps_since_meal >= 3:
                reserve += 1
            elif v.steps_since_meal >= 2 and v.location == "Cave":
                reserve += 1

        free = [c for c in components
                if c not in assigned and c.steps_since_meal < 4]
        while len(free) >= 2:
            want_warrior = total_warriors < 4
            cost = 12 if want_warrior else 10
            if wheat - cost < reserve:
                break
            pair = free[:2]
            free = free[2:]
            wheat -= cost
            group = "spawn warrior" if want_warrior else "spawn farmer"
            for c in pair:
                put(c, group)

        # 4. Everyone else farms.
        for c in components:
            put(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes one step: leave at ssm == 4 so they can eat
            # before starving (6 steps without food).
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```