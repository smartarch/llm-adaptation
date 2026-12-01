The problem: with the stricter eating rule the wheat stockpile never reached 30 before spawning/consumption balanced it out, so `attack_started` never flipped — everyone farmed forever. I fixed this by (1) triggering the assault at a lower threshold (wheat ≥ 25) **or** after step 12 as a hard fallback, and (2) spawning warriors during the economy phase instead of delaying all spawning until the assault, so there are always warriors ready to attack.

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
        n_warriors = len(environment.warriors)

        # Start the assault when we have wheat reserves, enough warriors,
        # or when time is running out (hard fallback).
        if wheat >= 25 or dragon_hp < 100 or step >= 12:
            self.attack_started = True

        spawn = []
        eaters = []
        farmers = []
        cave_goers = []

        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
                continue
            if self.attack_started and c.role == "Warrior":
                cave_goers.append(c)
            else:
                farmers.append(c)

        # Spawning: only when nobody is close to starving.
        anyone_hungry = any(v.steps_since_meal >= 3 for v in all_villagers)
        if not anyone_hungry and len(farmers) >= 2:
            if not self.attack_started:
                # Grow the population with cheap farmers first.
                if wheat >= 22 and len(farmers) >= 4:
                    spawn = farmers[:2]
                    farmers = farmers[2:]
                    # Prefer spawning warriors to speed up the kill.
                    if wheat >= 34:
                        for c in spawn:
                            environment.assign_group(c, ids["spawn warrior"])
                    else:
                        for c in spawn:
                            environment.assign_group(c, ids["spawn farmer"])
                    spawn = []
            elif wheat >= 45 and len(farmers) >= 4 and n_warriors < 6:
                spawn = farmers[:2]
                farmers = farmers[2:]

        for c in farmers:
            environment.assign_group(c, ids["farm"])
        for c in cave_goers:
            environment.assign_group(c, ids["cave"])
        for c in eaters:
            environment.assign_group(c, ids["eat"])
        for c in spawn:
            environment.assign_group(c, ids["spawn warrior"])

    def assign_in_cave(self, components, environment, group_ids, step):
        ids = {g: group_ids[i] for i, g in enumerate(
            ["attack", "cave", "village"])}
        for c in components:
            # travel takes 1 step; leave early enough to eat in time
            if c.steps_since_meal >= 3:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])
```