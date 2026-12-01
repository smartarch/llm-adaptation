import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    POP_CAP = 12

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        total = n_farmers + n_warriors

        # 1) Eating first
        unassigned = []
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
            else:
                unassigned.append(c)

        # 2) Spawning - only assign if wheat is definitely sufficient
        def try_spawn(group, cost, wanted):
            nonlocal wheat, total
            while len(unassigned) >= 2 and wanted > 0 and total < self.POP_CAP \
                    and wheat >= cost + 2:
                pair = [unassigned.pop(0), unassigned.pop(0)]
                for c in pair:
                    environment.assign_group(c, group)
                wheat -= cost
                total += 1
                wanted -= 1

        # Warriors are the only damage source - prioritize them
        if n_warriors < 6:
            try_spawn("spawn warrior", 12, 2)
        if n_farmers < 4:
            try_spawn("spawn farmer", 10, 1)

        # 3) Warriors to the cave, farmers to the farm
        for c in unassigned:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes 1 step; leave at step 3 to eat in time (4 on arrival)
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")