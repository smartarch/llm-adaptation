from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False

    def _check_attack_started(self, environment):
        if environment.dragon.hp < 100:
            self.attack_started = True

    def assign_in_village(self, components, environment, group_ids, step: int):
        self._check_attack_started(environment)
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)

        spawned_pairs = 0
        for c in components:
            starving_soon = c.steps_since_meal >= 5
            if starving_soon:
                # last chance to eat before starving
                environment.assign_group(c, "eat")
                continue
            if c.role == "Warrior":
                if wheat >= 45 and total_warriors < 6 and spawned_pairs < 2:
                    environment.assign_group(c, "spawn warrior")
                    spawned_pairs += 1
                    continue
                if wheat >= 25 or self.attack_started:
                    environment.assign_group(c, "cave")
                    continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        self._check_attack_started(environment)
        for c in components:
            # hungry: head home so they can eat before starving (travel takes 1 step)
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
                continue
            # badly wounded: retreat
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")