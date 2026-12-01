**Strategy description:**

- **In the Village:** Priority 1 is eating — any villager with `steps_since_meal >= 4` is assigned to "eat" (so they never hit the 6-step starvation limit, accounting for travel time back from the Cave). Remaining villagers farm to build wheat. Early on (while the dragon is being softened and population is low), surplus wheat is used to spawn more warriors (the dragon deals 3 damage), falling back to farming otherwise.
- **In the Cave:** Healthy, non-starving warriors and farmers attack the dragon. Any cave villager whose `steps_since_meal >= 4` is sent back to the Village (travel takes one step, so they arrive with counter at 5 and eat there in time). Nobody stays idle in the cave unless starving in transit.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def _gid(self, group_ids, name):
        if isinstance(group_ids, dict):
            return group_ids[name]
        return group_ids.index(name)

    def assign_in_village(self, components, environment, group_ids, step: int):
        gid = lambda n: self._gid(group_ids, n)
        wheat = environment.farm.wheat
        total = len(environment.warriors) + len(environment.farmers)

        for c in components:
            # Eat first: must eat by step 6 of hunger; eat at 4 to leave
            # margin (return trips from the cave take a step).
            if c.steps_since_meal >= 4 and wheat >= 1:
                environment.assign_group(c, gid("eat"))
                wheat -= 1
                continue
            # Build up forces early: spawn warriors when affordable,
            # otherwise farm to accumulate wheat.
            if wheat >= 12 and total < 12 and step < 20:
                environment.assign_group(c, gid("spawn warrior"))
                wheat -= 12
                total += 1
            else:
                environment.assign_group(c, gid("farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        gid = lambda n: self._gid(group_ids, n)
        for c in components:
            # Starving villagers deal no damage; send them home to eat
            # in time (travel takes one step).
            if c.steps_since_meal >= 4:
                environment.assign_group(c, gid("village"))
            else:
                environment.assign_group(c, gid("attack"))
```