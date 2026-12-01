

Looking at the failures, I see three critical bugs:
1. **"Not enough wheat for eat/spawn"** — I must check actual wheat before assigning to eat/spawn, and fallback if insufficient
2. **"Component not assigned"** — fallbacks need to ensure every component gets an assignment
3. **Dragon not killed** — need continuous warrior rotation; send warriors with sm ≤ 3 so they attack multiple times, and spawn aggressively

I'll also make the warrior rotation tighter: send when sm ≤ 3, recall from cave at sm ≥ 4 (so they arrive village at sm=5, eat before starvation). Each warrior gets 3 attacks per cycle.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)

        assignments = {}
        # Track wheat we plan to use this step
        planned_wheat_use = 0

        # P1: Eat for villagers about to starve (sm >= 5). Only if wheat available.
        for c in components:
            if c.steps_since_meal >= 5 and (wheat - planned_wheat_use) >= 1:
                assignments[c] = "eat"
                planned_wheat_use += 1

        # P2: Eat for villagers at sm == 4 (will be at 5 next step, still OK but tight)
        # Only do this if we have plenty of wheat
        if wheat - planned_wheat_use > total_villagers:
            for c in components:
                if c not in assignments and c.steps_since_meal >= 4 and (wheat - planned_wheat_use) >= 1:
                    assignments[c] = "eat"
                    planned_wheat_use += 1

        # P3: Spawn warrior if few warriors and wheat allows
        remaining = [c for c in components if c not in assignments]
        if total_warriors < 4 and dragon_hp > 0:
            # Need 2 villagers that are fed enough to spawn
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 3]
            if len(spawn_pool) >= 2 and (wheat - planned_wheat_use) >= 12:
                assignments[spawn_pool[0]] = "spawn warrior"
                assignments[spawn_pool[1]] = "spawn warrior"
                planned_wheat_use += 12

        # P4: Spawn farmer if few farmers and wheat allows (for production)
        remaining = [c for c in components if c not in assignments]
        if total_farmers < 3 and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 3]
            if len(spawn_pool) >= 2 and (wheat - planned_wheat_use) >= 10:
                assignments[spawn_pool[0]] = "spawn farmer"
                assignments[spawn_pool[1]] = "spawn farmer"
                planned_wheat_use += 10

        # P5: Send warriors to cave (sm <= 3 so they arrive sm <= 4 and can attack a few times)
        remaining = [c for c in components if c not in assignments]
        warriors_to_send = sorted(
            [c for c in remaining if c.role == "Warrior" and c.steps_since_meal <= 3 and c.hp >= 3],
            key=lambda x: x.steps_since_meal
        )
        for c in warriors_to_send:
            assignments[c] = "cave"

        # P6: Final safety - anything with sm >= 4 that wasn't eaten (no wheat) just farms
        # and any leftover farmers/warriors farm
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        assignments = {}
        for c in components:
            # Dragon dead - everyone goes home
            if dragon_hp <= 0:
                assignments[c] = "village"
                continue

            # Must leave to eat: sm=4 in cave -> village sm=5 -> eat sm=6 (still OK, eat resets)
            # Actually at sm=5 next step (village) is still not starving. At sm=6 they starve.
            # Leave at sm >= 4: arrive village sm=5, eat. Safe.
            if c.steps_since_meal >= 4:
                assignments[c] = "village"
                continue

            # Very low HP - retreat to survive
            if c.hp <= 1:
                assignments[c] = "village"
                continue

            # Otherwise attack
            assignments[c] = "attack"

        for c, group in assignments.items():
            environment.assign_group(c, group)
```