import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    EAT_THRESHOLD = 4
    MAX_WARRIORS = 6

    def assign_in_village(self, components, environment, group_ids, step: int):
        ids = {name: i for i, name in enumerate(group_ids)}
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        spawning = False

        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                environment.assign_group(c, ids["eat"])
                continue
            # decide spawning: one pair of villagers spawns a warrior
            if not spawning and n_warriors < self.MAX_WARRIORS and wheat >= 12 and n_farmers >= 2:
                environment.assign_group(c, ids["spawn warrior"])
                wheat -= 12
                n_warriors += 1
                n_farmers -= 1
                spawning = True
                continue
            if c.role == "Warrior":
                environment.assign_group(c, ids["cave"])
            else:
                environment.assign_group(c, ids["farm"])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        ids = {name: i for i, name in enumerate(group_ids)}
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])