from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        reserve = total_villagers + 2
        spawn_w = 0
        spawn_f = 0

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                # aggressively grow the attack force while affordable
                if total_warriors < 8 and \
                        wheat - 12 * (spawn_w + 1) >= reserve:
                    environment.assign_group(c, "spawn warrior")
                    spawn_w += 1
                    continue
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                    continue
                environment.assign_group(c, "farm")
                continue

            # Farmer: fuel the economy; occasionally spawn more villagers early
            if total_villagers < 5 and spawn_f < 2 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve + 10:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # must leave now (>= 4) to arrive in the Village and eat by step 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")