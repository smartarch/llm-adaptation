**Changes made:**

The remaining optional violation: warriors with `ssm >= 3` were sent to the Cave, arrived with `ssm == 4`, and immediately had to turn back — only 1 attack (or 0). Fix: warriors with `ssm >= 3` are instead assigned to **"eat"** in the village (cheap, resets the meal counter), so they leave for the Cave fully fed and get 3+ attack steps in before needing to return. Warriors with `ssm <= 2` go straight to the Cave, where they attack at ssm 2, 3 and head home at ssm 3 — comfortably ≥ 2 attacks per visit.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    POP_CAP = 14

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_villagers = list(environment.farmers) + list(environment.warriors)
        total = len(all_villagers)

        # 1) Strict first priority: eat (at ssm >= 3 for a step of slack)
        fed = set()
        unassigned = []
        for c in components:
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, "eat")
                wheat -= 1
                fed.add(id(c))
            else:
                unassigned.append(c)

        # 2) Reserve: every villager (anywhere) with ssm >= 2 that wasn't
        #    fed this step will need a meal within ~2 steps -> 1 wheat each.
        reserve = sum(1 for v in all_villagers
                      if v.steps_since_meal >= 2 and id(v) not in fed)
        hungry_unfed = any(c.steps_since_meal >= 3 for c in unassigned)

        # 3) Spawning - only when wheat covers cost + all upcoming meals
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

        # 4) Warriors with a fresh meal go to the cave; hungry ones eat now
        #    (so they leave for the cave fed and get >= 2 attacks per visit)
        for c in unassigned:
            if c.role == "Warrior":
                if c.steps_since_meal <= 2:
                    environment.assign_group(c, "cave")
                elif wheat >= 1:
                    environment.assign_group(c, "eat")
                    wheat -= 1
                    fed.add(id(c))
                else:
                    environment.assign_group(c, "farm")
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