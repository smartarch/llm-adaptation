The losses came from drifting too far from the original winning design: lowering the assault trigger and the village eating threshold disrupted the economy that made the first version win. The only real bug in the original version was the Cave timing — warriors left at `steps_since_meal >= 5`, but with 1 step of travel they arrived in the Village already at 6 steps without food and starved. So I reverted to the winning version exactly and made the single necessary change: cave warriors head home at `>= 4` (arriving with 5, eating in time), while everything else (assault trigger at wheat ≥ 40, spawn thresholds, village eating at ≥ 5) stays as in the 100%-win version.

```py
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
            if c.steps_since_meal >= 5:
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
            # Travel takes 1 step: leaving at ssm >= 4 means arriving in
            # the Village with ssm = 5, then eating before starvation (6).
            # Leaving at >= 5 arrived too late and caused starvation.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])
```