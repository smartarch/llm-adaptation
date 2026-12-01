from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors = len(environment.warriors)

        # Eat anyone hungry (returns from cave arrive at 4, eat immediately)
        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")

        rest = [c for c in components if c.steps_since_meal < 4]
        farmers = [c for c in rest if c.role == "Farmer"]

        # Decide what (if anything) to spawn
        spendable = wheat - total_villagers  # keep 1 meal per villager in reserve
        spawn_group = None
        cost = 0
        if total_villagers < 5:
            if warriors == 0 or (total_villagers < 5 and spendable >= 12):
                if warriors == 0 or spendable < 10:
                    spawn_group, cost = "spawn warrior", 12
                else:
                    spawn_group, cost = "spawn warrior", 12
            elif spendable >= 10:
                spawn_group, cost = "spawn farmer", 10

        spawned = False
        if spawn_group and len(farmers) >= 2 and wheat >= cost + total_villagers:
            environment.assign_group(farmers[0], spawn_group)
            environment.assign_group(farmers[1], spawn_group)
            spawned = True
            farmers = farmers[2:]

        # Everyone else: warriors to the cave, farmers to the farm
        for c in rest:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Travel takes 1 step: at 4 they must leave now to eat at 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")