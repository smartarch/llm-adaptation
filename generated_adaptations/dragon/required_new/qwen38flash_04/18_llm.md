

The issue is a simple typo: `def __init__(self, self, **kwargs)` has a duplicate `self`. Let me fix this and ensure the strategy is solid.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        assigned = set()
        remaining_wheat = wheat

        # --- Phase 1: Eat (highest priority) ---
        for c in components:
            if c.steps_since_meal >= 4 and remaining_wheat >= 1:
                environment.assign_group(c, "eat")
                remaining_wheat -= 1
                assigned.add(c)

        available = [c for c in components if c not in assigned]
        if not available:
            return

        warriors_avail = [c for c in available if c.role == "Warrior"]
        farmers_avail = [c for c in available if c.role == "Farmer"]

        # --- Phase 2: Count upcoming meals for next step ---
        next_step_eaters = 0
        for c in environment.warriors:
            if c not in assigned and c.steps_since_meal >= 3:
                next_step_eaters += 1
        for c in environment.farmers:
            if c not in assigned and c.steps_since_meal >= 3:
                next_step_eaters += 1

        # --- Phase 3: Endgame dump ---
        if dragon_hp <= 18 or step >= 26:
            for c in warriors_avail + farmers_avail:
                if c not in assigned:
                    environment.assign_group(c, "cave")
                    assigned.add(c)
            for c in components:
                if c not in assigned:
                    if remaining_wheat >= 1:
                        environment.assign_group(c, "eat")
                        remaining_wheat -= 1
                    else:
                        environment.assign_group(c, "farm")
                    assigned.add(c)
            return

        # --- Phase 4: Send all warriors to cave ---
        for w in warriors_avail:
            environment.assign_group(w, "cave")
            assigned.add(w)

        # --- Phase 5: Decide spawns for farmers ---
        num_farmers = len(farmers_avail)
        num_spawns = 0
        while num_farmers - 2 * (num_spawns + 1) >= 0:
            test_farmers_farming = num_farmers - 2 * (num_spawns + 1)
            test_wheat_end = remaining_wheat - 12 * (num_spawns + 1) + 5 * test_farmers_farming
            if test_wheat_end >= next_step_eaters:
                num_spawns += 1
            else:
                break
            if step >= 18:
                break

        # Assign spawn warrior groups
        for i in range(num_spawns):
            environment.assign_group(farmers_avail[2 * i], "spawn warrior")
            environment.assign_group(farmers_avail[2 * i + 1], "spawn warrior")
            assigned.add(farmers_avail[2 * i])
            assigned.add(farmers_avail[2 * i + 1])

        # Remaining farmers farm
        for f in farmers_avail[2 * num_spawns:]:
            environment.assign_group(f, "farm")
            assigned.add(f)

        # --- Catch-all safety net ---
        for c in components:
            if c not in assigned:
                if remaining_wheat >= 1:
                    environment.assign_group(c, "eat")
                    remaining_wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                assigned.add(c)

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Must leave cave at steps_since_meal >= 4
            # Travel 1 step -> arrive village at steps=5 -> eat that step
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Retreat if dying and not endgame
            elif c.hp <= 1 and dragon_hp > 12:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```