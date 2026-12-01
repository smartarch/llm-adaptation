import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    @staticmethod
    def _gid(group_ids, name):
        if isinstance(group_ids, dict):
            return group_ids[name]
        return name if name in group_ids else list(group_ids)[0]

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        warriors = len(environment.warriors)
        farmers = len(environment.farmers)
        total = warriors + farmers

        # Reserve wheat for hungry villagers travelling home from the
        # Cave - they will need a meal on arrival.
        reserve = sum(1 for v in environment.warriors + environment.farmers
                      if v.location == "Cave" and v.steps_since_meal >= 4)

        order = sorted(components, key=lambda c: -c.steps_since_meal)
        farmer_pool = sum(1 for c in components if c.role == "Farmer")
        w_spawns = 0
        f_spawned = False
        for c in order:
            # Top priority: never let anyone reach 6 steps without food.
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                continue
            # Fed warriors head to the Cave for constant pressure.
            if c.role == "Warrior":
                environment.assign_group(c, self._gid(group_ids, "cave"))
                continue
            # Farmers from now on.
            farmer_pool -= 1
            # Tiny population: grow the food engine first (pair spawn).
            if (not f_spawned and total < 5 and wheat >= 10 + reserve
                    and farmer_pool >= 1):
                environment.assign_group(c, self._gid(group_ids, "spawn farmer"))
                wheat -= 10
                farmers += 1
                total += 1
                f_spawned = True
                continue
            # Spawn warriors in pairs while wheat allows and farmers remain.
            if (wheat >= 12 + reserve and warriors < 10 and w_spawns < 2
                    and farmer_pool >= 1):
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                w_spawns += 1
                continue
            environment.assign_group(c, self._gid(group_ids, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        cave_now = [v for v in environment.warriors + environment.farmers
                    if v.location == "Cave"]
        for c in sorted(components, key=lambda x: -x.steps_since_meal):
            if c.steps_since_meal >= 4:
                # Hard limit: must leave now (travel takes one step),
                # arriving home at counter 5 to eat in time.
                environment.assign_group(c, self._gid(group_ids, "village"))
            else:
                environment.assign_group(c, self._gid(group_ids, "attack"))