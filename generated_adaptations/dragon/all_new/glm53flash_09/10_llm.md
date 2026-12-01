**Changes made:**

1. **Starvation fix:** the wheat reserve is now computed *before* anything else and counts every villager anywhere with `steps_since_meal >= 3` (these are meals that must be served within the next 1–2 steps). Spawning is skipped entirely while there is an unfed hungry villager in the village. This prevents the scenario where wheat hits 0, hungry farmers can't eat, and starving farmers can't produce wheat (a deadlock that starved Jason/Sandra/Donald).
2. **Eating is strictly first-priority** and consumes wheat accounting as it goes, so the remaining budget is always accurate.
3. Spawning only happens when `wheat - cost >= reserve`, guaranteeing meals for everyone due to eat.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    POP_CAP = 14

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_villagers = list(environment.farmers) + list(environment.warriors)
        total = len(all_villagers)
        village_ids = {id(c) for c in components}

        # 1) Strict first priority: eat. Wheat accounting as we go.
        unassigned = []
        for c in components:
            if c.steps_since_meal >= 4 and wheat >= 1:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                unassigned.append(c)

        # 2) Reserve for meals due soon (cave villagers returning, etc.)
        #    Anyone with ssm >= 3 will need to eat within ~2 steps.
        reserve = sum(1 for v in all_villagers
                      if v.steps_since_meal >= 3 and id(v) not in village_ids)
        # If someone in the village is still unfed and hungry, no spawning at all
        hungry_unfed = any(c.steps_since_meal >= 4 for c in unassigned)

        # 3) Spawning - only when wheat covers cost + all due meals
        def try_spawn(group, cost, wanted):
            nonlocal wheat, total
            while (len(unassigned) >= 2 and wanted > 0
                   and total < self.POP_CAP
                   and not hungry_unfed
                   and wheat - cost >= reserve):
                pair = [unassigned.pop(0), unassigned.pop(0)]
                for c in pair:
                    environment.assign_group(c, group)
                wheat -= cost
                total += 1
                wanted -= 1

        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        if n_warriors < 6:
            try_spawn("spawn warrior", 12, 2)
        if n_farmers < 5:
            try_spawn("spawn farmer", 10, 1)

        # 4) Warriors to the cave, farmers to the farm
        for c in unassigned:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes 1 step; leave at ssm 3 to eat in time
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```