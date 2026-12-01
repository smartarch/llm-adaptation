**Changes made:**

The root cause of the starvation: the wheat reserve excluded villagers *in the village* whose `steps_since_meal` was already ≥ 3 but who hadn't been fed yet this step (they would need a meal next step, but the reserve didn't count them, so spawning ate the wheat they needed). Additionally, waiting until `ssm >= 4` to eat left no slack when wheat was tight. Fixes:

1. **Eat earlier:** villagers in the village eat at `ssm >= 3`, giving a full step of slack.
2. **Reserve now counts everyone** (village *and* cave) with `ssm >= 2` who hasn't been fed this step — every one of them will need 1 wheat within the next couple of steps. Spawning is only allowed if `wheat - cost >= reserve`, and blocked entirely if any hungry villager in the village remains unfed.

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