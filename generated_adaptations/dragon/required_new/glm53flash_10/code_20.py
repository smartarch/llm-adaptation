from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False

    def assign_in_village(self, components, environment, group_ids, step):
        ids = {g: group_ids[i] for i, g in enumerate(
            ["farm", "cave", "spawn farmer", "spawn warrior", "eat"])}
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = list(environment.warriors) + list(environment.farmers)
        n_villagers = len(all_villagers)

        # Decide whether to start the assault
        if wheat >= 40 or dragon_hp < 100:
            self.attack_started = True

        spawn_farmers = []
        spawn_warriors = []
        eaters = []
        farmers = []
        cave_goers = []

        for c in components:
            # Eat at >= 4: one step earlier than before, fixing the
            # starvation at step 7 while barely affecting the economy.
            if c.steps_since_meal >= 4:
                eaters.append(c)
                continue
            if self.attack_started:
                if c.role == "Warrior":
                    cave_goers.append(c)
                else:
                    farmers.append(c)
            else:
                farmers.append(c)

        # Spawning: use two spare farmers if wheat allows
        if not self.attack_started and len(farmers) >= 2 and wheat >= 30:
            spawn_farmers = farmers[:2]
            farmers = farmers[2:]
        elif self.attack_started and len(farmers) >= 2 and wheat >= 45 \
                and n_villagers < 10:
            spawn_warriors = farmers[:2]
            farmers = farmers[2:]

        for c in farmers:
            environment.assign_group(c, ids["farm"])
        for c in cave_goers:
            environment.assign_group(c, ids["cave"])
        for c in eaters:
            environment.assign_group(c, ids["eat"])
        for c in spawn_farmers:
            environment.assign_group(c, ids["spawn farmer"])
        for c in spawn_warriors:
            environment.assign_group(c, ids["spawn warrior"])

    def assign_in_cave(self, components, environment, group_ids, step):
        ids = {g: group_ids[i] for i, g in enumerate(
            ["attack", "cave", "village"])}
        for c in components:
            # Travel takes 1 step: leave at >= 4 so they arrive in the
            # Village with steps_since_meal = 5 and eat in time.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])