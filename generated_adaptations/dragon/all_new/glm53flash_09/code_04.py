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