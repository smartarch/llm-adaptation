The core issue is that with few/no starting warriors, damage output was far too low to overcome the Dragon's regeneration (5 HP/step whenever nobody attacks). I rewrote the strategy around a warrior-production engine: farmers keep farming, and every spare wheat is immediately converted into new warriors via the spawn group; the assault starts as soon as there are 4 warriors (or by step 8 as a fallback), and cave warriors rotate home strictly on the eating timer so they never starve while keeping the Dragon under near-continuous attack.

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

        n_warriors = len(environment.warriors)
        all_villagers = list(environment.warriors) + list(environment.farmers)

        # Start the assault as soon as we have a decent war band,
        # or as a hard fallback when time is running out.
        if n_warriors >= 4 or step >= 8:
            self.attack_started = True

        eaters = []
        farmers = []
        cave_goers = []
        spawn_pairs = []

        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
                continue
            if self.attack_started and c.role == "Warrior":
                cave_goers.append(c)
            else:
                farmers.append(c)

        # Convert spare wheat into new warriors as fast as possible.
        anyone_hungry = any(v.steps_since_meal >= 3 for v in all_villagers)
        if not anyone_hungry and len(farmers) >= 2:
            # Keep a small reserve for food, spend the rest on warriors.
            budget = wheat - 6
            while budget >= 12 and len(farmers) >= 2:
                spawn_pairs.append(farmers[:2])
                farmers = farmers[2:]
                budget -= 12

        for pair in spawn_pairs:
            for c in pair:
                environment.assign_group(c, ids["spawn warrior"])
        for c in farmers:
            environment.assign_group(c, ids["farm"])
        for c in cave_goers:
            environment.assign_group(c, ids["cave"])
        for c in eaters:
            environment.assign_group(c, ids["eat"])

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