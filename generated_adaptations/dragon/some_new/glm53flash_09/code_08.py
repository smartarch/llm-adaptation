from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)

        hungry = [c for c in components if c.steps_since_meal >= 4]
        free = [c for c in components if c.steps_since_meal < 4]
        for c in hungry:
            environment.assign_group(c, "eat")

        spawned = []
        # Grow population when tiny (hint), otherwise keep producing warriors.
        if n_all < 5 and wheat >= n_all + 10:
            candidates = [c for c in free if c.role == "Farmer"] or free
            spawned = candidates[:2]
            for c in spawned:
                environment.assign_group(c, "spawn farmer")
                wheat -= 10
        elif wheat >= 12 + n_all:
            candidates = free[len(spawned):len(spawned) + 2]
            spawned.extend(candidates)
            for c in candidates:
                environment.assign_group(c, "spawn warrior")
                wheat -= 12

        spawned_ids = {id(c) for c in spawned}
        for c in free:
            if id(c) in spawned_ids:
                continue
            if c.role == "Warrior" and wheat >= 10:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")