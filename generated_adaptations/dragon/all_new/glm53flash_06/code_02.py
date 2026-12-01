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