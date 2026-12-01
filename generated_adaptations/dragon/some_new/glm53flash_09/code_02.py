from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        spawn_assigned = 0
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                continue
            if wheat >= 25 and spawn_assigned < 2:
                environment.assign_group(c, "spawn warrior")
                spawn_assigned += 1
                wheat -= 6  # rough half-share of the cost, keeps pairs feasible
                continue
            if c.role == "Warrior" and wheat >= 15:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")