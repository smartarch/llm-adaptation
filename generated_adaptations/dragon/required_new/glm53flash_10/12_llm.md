The regression came from pulling warriors home at `steps_since_meal >= 3`: this slashed their attack uptime, and the Dragon's 5 HP/step regeneration during attack gaps cancelled out all damage. The minimum safe threshold is `>= 4` in the Cave (leaving at 4 → arrive with 5 → eat in time). To prevent a regeneration gap entirely, I added staggering: after eating, each warrior waits a rotating number of extra steps in the Village (farming meanwhile) before heading back, so their return trips are phase-shifted and someone is almost always attacking. Warrior spawning keeps building the war band for burst damage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False
        self._return_step = {}   # villager id -> step at which they may head back
        self._rot = 0

    def assign_in_village(self, components, environment, group_ids, step):
        ids = {g: group_ids[i] for i, g in enumerate(
            ["farm", "cave", "spawn farmer", "spawn warrior", "eat"])}
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = list(environment.warriors) + list(environment.farmers)
        n_villagers = len(all_villagers)

        if wheat >= 35 or dragon_hp < 100 or step >= 15:
            self.attack_started = True

        spawn_farmers = []
        spawn_warriors = []
        eaters = []
        farmers = []
        cave_goers = []

        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
                if c.role == "Warrior":
                    # stagger the return trip to keep the Dragon under
                    # continuous attack (rotating 0/1/2 extra steps)
                    self._return_step[id(c)] = step + (self._rot % 3)
                    self._rot += 1
                continue
            if self.attack_started and c.role == "Warrior":
                if self._return_step.get(id(c), 0) <= step:
                    cave_goers.append(c)
                else:
                    farmers.append(c)  # wait in the village, help on the farm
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
            # Travel takes 1 step; leaving at 4 means arriving with 5,
            # eating right on time. Leaving any later risks starvation.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])
```