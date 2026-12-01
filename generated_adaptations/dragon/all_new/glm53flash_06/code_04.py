import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    @staticmethod
    def _gid(group_ids, name):
        if isinstance(group_ids, dict):
            return group_ids[name]
        # group_ids is a list of valid group identifiers (names)
        return name if name in group_ids else list(group_ids)[0]

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total = len(environment.warriors) + len(environment.farmers)
        warriors = len(environment.warriors)

        for c in components:
            # Eating is the top priority - must not exceed 6 steps hungry.
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                continue
            # If we have no warriors at all, spawning one is critical.
            if warriors == 0 and wheat >= 12:
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                continue
            # Grow the army while wheat is plentiful and population modest.
            if wheat >= 12 and warriors < 6 and total < 12:
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                continue
            environment.assign_group(c, self._gid(group_ids, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Send hungry villagers home: travel takes 1 step, so they
            # arrive and can eat before hitting the 6-step limit.
            if c.steps_since_meal >= 3:
                environment.assign_group(c, self._gid(group_ids, "village"))
            else:
                environment.assign_group(c, self._gid(group_ids, "attack"))