## Strategy

The core idea is a phased economy-then-assault plan:

1. **Eating first**: Any villager with `steps_since_meal >= 5` eats (in the village) or heads back to the village (in the cave) to avoid starving. Starved villagers deal no damage, so feeding is a hard priority.
2. **Economy phase**: While wheat is low, most villagers farm to build up reserves; a pair of farmers is kept as spawn group when wheat allows, to grow the population (spawn farmers if wheat > 40, warriors if > 50, using the cheaper pair first).
3. **Assault phase**: Once wheat reserves are sufficient (say ≥ 40), all warriors go to the Cave and attack; farmers keep farming to sustain food. Warriors with low HP return to the village to recover as "eat" candidates, but since there's no healing beyond eating, they just keep attacking unless hungry.
4. In the cave, hungry warriors are sent back to "village" (to eat next step), the rest "attack". Everyone is explicitly reassigned every step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False

    def _hungry(self, c):
        return c.steps_since_meal >= 5

    def assign_in_village(self, components, environment, group_ids, step):
        ids = {g: group_ids[i] for i, g in enumerate(
            ["farm", "cave", "spawn farmer", "spawn warrior", "eat"])}
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Population overview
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
            if self._hungry(c):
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
            if self._hungry(c):
                # go home to eat
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])
```