The heavy warrior-spawning logic emptied the farm workforce and collapsed the wheat economy, so the Dragon regenerated faster than we could hurt it. The best-performing version was the first one (100% win rate), so I reverted to that structure and only fixed the actual constraint violations: eating one step earlier in the village (≥4) and leaving the Cave one step earlier (≥3, so the 1-step travel lands them in time), plus a hard fallback that starts the assault by step 15 so the game can't stall in the economy phase.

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

        # Start the assault when wheat reserves are built up, or as a
        # hard fallback so we never stall in the economy phase.
        if wheat >= 35 or dragon_hp < 100 or step >= 15:
            self.attack_started = True

        spawn_farmers = []
        spawn_warriors = []
        eaters = []
        farmers = []
        cave_goers = []

        for c in components:
            # Eat early enough: eat at >= 4 leaves a safety margin
            # (starvation kicks in after 6 consecutive steps).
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

        # Spawning: only when nobody is close to starving.
        anyone_hungry = any(v.steps_since_meal >= 3 for v in all_villagers)
        if not anyone_hungry:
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
            # Travel takes 1 step; leave at >= 3 so they can eat in time.
            if c.steps_since_meal >= 3:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])
```