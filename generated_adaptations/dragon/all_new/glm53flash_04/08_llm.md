The failures were caused by spawning draining the wheat needed for meals: villagers then couldn't eat (invalid "eat" assignment → no group at all → starvation). Fixes:

1. **Wheat-aware eating:** only assign "eat" when there is wheat; otherwise the villager farms (so they always get a group).
2. **Meal reserve before spawning:** compute how many villagers (everywhere) will need a meal in the next few steps and keep that much wheat in reserve; spawn only from the surplus.
3. Eat at `ssm >= 4` (instead of 5) to leave more slack and spread meals, which also prevents the "wheat ran out exactly when many are due" cascade.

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
        num_villagers = len(all_villagers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        total_warriors = len(environment.warriors)

        # Reserve: meals due for everyone whose hunger clock is running out
        # (villagers in the Cave will come home and eat too).
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        reserve = max(reserve, num_villagers // 2)

        # 1. Hungry villagers eat (leave slack before starving at 6).
        for c in components:
            if c.steps_since_meal >= 4 and wheat >= 1:
                put(c, "eat")
                wheat -= 1

        # 2. Send healthy, recently-fed warriors to the Cave (continuous damage,
        #    the Dragon regenerates 5 HP/step when unattacked).
        for c in components:
            if c in assigned:
                continue
            if (c.role == "Warrior" and c.hp >= 4 and c.steps_since_meal <= 2
                    and warriors_in_cave < max(1, total_warriors)):
                put(c, "cave")

        # 3. Spawn villagers only from the surplus above the meal reserve.
        #    Prefer Warriors while we have few (they kill the Dragon).
        free = [c for c in components
                if c not in assigned and c.steps_since_meal < 4]
        while len(free) >= 2:
            want_warrior = total_warriors + warriors_in_cave < 3
            cost = 12 if want_warrior else 10
            if wheat - cost < reserve + num_villagers:
                break
            pair = free[:2]
            free = free[2:]
            wheat -= cost
            if want_warrior:
                group = "spawn warrior"
            else:
                group = "spawn farmer"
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