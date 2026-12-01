from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD_VILLAGE = 4   # eat when this hungry in the village
    EAT_THRESHOLD_CAVE = 3      # head home when this hungry in the cave

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE]

        # everyone hungry eats first
        for c in hungry:
            environment.assign_group(c, "eat")

        rest = [c for c in components if c not in hungry]

        # warriors who just ate go fight; everyone else farms
        attackers_ready = []
        farmers_pool = []
        for c in rest:
            if c.role == "Warrior" and c.steps_since_meal <= 1 and c.hp >= 3:
                attackers_ready.append(c)
            else:
                farmers_pool.append(c)

        for c in farmers_pool:
            environment.assign_group(c, "farm")

        # spawning: keep a wheat buffer for food, then invest
        food_reserve = len(hungry) + 2
        spawn_pair = None
        if wheat - food_reserve >= 12 and len(farmers_pool) >= 2:
            # prefer spawning warriors when rich, farmers to grow economy
            if wheat - food_reserve >= 24:
                spawn_pair = farmers_pool[:2]
                spawn_group = "spawn warrior"
            elif wheat - food_reserve >= 10:
                spawn_pair = farmers_pool[:2]
                spawn_group = "spawn farmer"
        if spawn_pair:
            for c in spawn_pair:
                environment.assign_group(c, spawn_group)
                farmers_pool.remove(c)
            for c in farmers_pool:
                environment.assign_group(c, "farm")

        for c in attackers_ready:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # go home to eat in time, or if too weak to be useful
            if c.steps_since_meal >= self.EAT_THRESHOLD_CAVE or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")