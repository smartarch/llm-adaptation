from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        # Rough food upkeep for the coming steps
        food_reserve = total_villagers * 3
        spawn_budget = wheat - food_reserve

        spawned_farmer = False
        spawned_warrior = False

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            # Prefer spawning warriors (best attackers) when rich
            if not spawned_warrior and spawn_budget >= 12 + 6:
                environment.assign_group(c, "spawn warrior")
                spawned_warrior = True
                spawn_budget -= 12
                continue
            if not spawned_farmer and spawn_budget >= 10 + 6:
                environment.assign_group(c, "spawn farmer")
                spawned_farmer = True
                spawn_budget -= 10
                continue

            if c.role == "Warrior":
                # Warriors are the main attack force
                environment.assign_group(c, "cave")
            else:
                # Farmers keep farming until wheat reserve is comfortable,
                # then join the assault
                if wheat < 20:
                    environment.assign_group(c, "farm")
                else:
                    environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 5:
                # Travel back so they can eat next step (before starving at 6)
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")