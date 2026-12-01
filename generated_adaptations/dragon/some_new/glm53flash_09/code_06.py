from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        all_villagers = len(environment.farmers) + len(environment.warriors)
        warriors_total = len(environment.warriors)

        hungry = [c for c in components if c.steps_since_meal >= 4]
        free = [c for c in components if c.steps_since_meal < 4]
        for c in hungry:
            environment.assign_group(c, "eat")

        spawned = []
        # Optional hint: grow population when small and wealthy.
        if all_villagers < 5 and wheat >= all_villagers + 10:
            farmers_free = [c for c in free if c.role == "Farmer"]
            candidates = farmers_free if len(farmers_free) >= 2 else free
            spawned = candidates[:2]
            for c in spawned:
                environment.assign_group(c, "spawn farmer")
                wheat -= 10

        # Hint: if there are no warriors, spawn one soon.
        elif warriors_total == 0 and wheat >= 12 + all_villagers:
            candidates = free[len(spawned):len(spawned) + 2]
            spawned.extend(candidates)
            for c in candidates:
                environment.assign_group(c, "spawn warrior")
                wheat -= 12

        spawned_ids = {id(c) for c in spawned}
        attackers_in_cave = sum(
            1 for w in environment.warriors if w.location == "Cave"
        )
        slots = max(0, 2 - attackers_in_cave)
        for c in free:
            if id(c) in spawned_ids:
                continue
            if c.role == "Warrior" and slots > 0 and wheat >= 15:
                environment.assign_group(c, "cave")
                slots -= 1
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")