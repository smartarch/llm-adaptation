**Changes made:**

1. **Fixed invalid spawn assignments:** wheat is now checked *before* assigning anyone to a spawn group, with a safety buffer, and a cap on population — every component is still always assigned.
2. **Fixed starving in the Cave:** cave villagers now return to the village when `steps_since_meal >= 3` (travel takes 1 step, so they arrive with 4 and can eat in time — the previous threshold of 5 was too late and wheat could run out).
3. **Warrior production:** spawning now strongly prioritizes warriors whenever there are fewer than 4 warriors (spawn groups always produce a new villager of the group's type, regardless of the parents' roles), so the dragon dies quickly — with 4 warriors attacking, the dragon takes a net ~7 damage/step.
4. **Eating buffer in the village** lowered to 4 steps to be robust against wheat shortages.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    POP_CAP = 12

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        total = n_farmers + n_warriors

        # 1) Eating first (buffer so a wheat shortage doesn't kill anyone)
        unassigned = []
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
            else:
                unassigned.append(c)

        # 2) Spawning - never assign unless we know wheat is sufficient
        def try_spawn(group, cost, candidates):
            nonlocal wheat, total
            spawned = False
            while len(candidates) >= 2 and total < self.POP_CAP and wheat >= cost + 8:
                pair = candidates[:2]
                for c in pair:
                    environment.assign_group(c, group)
                    candidates.remove(c)
                wheat -= cost
                total += 1
                spawned = True
            return spawned

        # Prioritize warriors: without them the dragon cannot be killed
        if n_warriors < 4:
            try_spawn("spawn warrior", 12, unassigned[:])
        if n_farmers < 4:
            try_spawn("spawn farmer", 10, unassigned[:])

        # 3) Warriors head to the cave, farmers keep farming
        for c in unassigned:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes 1 step; leave enough time to eat before 6 steps
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```