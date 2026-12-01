The Farmers-to-Cave endgame logic backfired (optional hint confirms they should stay in the Village), so I'm removing it. Instead, to fix seed 3's insufficient damage, I'll spawn Warriors much more aggressively: always Warriors while we have fewer than 5, then alternating:

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.spawn_toggle = 0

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
        #    Farmers stay in the Village - they keep the wheat economy going.
        for c in components:
            if c in assigned:
                continue
            if c.role == "Warrior" and c.hp >= 2 and c.steps_since_meal <= 3:
                put(c, "cave")

        # 3. Spawn new villagers from surplus wheat.
        #    Always spawn Warriors while we have fewer than 5, then
        #    alternate Warriors/Farmers to grow army and economy together.
        reserve = 0
        for v in all_villagers:
            if v.steps_since_meal >= 3:
                reserve += 1
            elif v.steps_since_meal >= 2 and v.location == "Cave":
                reserve += 1

        total_villagers = len(all_villagers)
        free = [c for c in components
                if c not in assigned and c.steps_since_meal < 4]
        while len(free) >= 2:
            if total_warriors < 5:
                want_warrior = True
            elif total_warriors < 8:
                want_warrior = self.spawn_toggle % 2 == 0
            else:
                want_warrior = total_villagers < 6
            cost = 12 if want_warrior else 10
            if wheat - cost < reserve:
                break
            pair = free[:2]
            free = free[2:]
            wheat -= cost
            group = "spawn warrior" if want_warrior else "spawn farmer"
            for c in pair:
                put(c, group)
            self.spawn_toggle += 1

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