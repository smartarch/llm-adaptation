The pattern across runs is now clear: the version with eat ≥ 4 / leave-cave ≥ 3 and wheat ≥ 40 trigger passed all constraints and won the wheat=15 variants, but the seed variants stalled in the economy phase (they have warriors from the start but wheat income was eaten up by meals before reaching 40). The `step >= 14` fallback "fix" made things worse by launching the attack too poor, getting villagers killed. The right fix is a smarter trigger: start the assault early when there are already enough warriors to make it worthwhile (warriors ≥ 3 and wheat ≥ 25), otherwise wait for the full 40-wheat reserve. That lets warrior-rich scenarios attack early while poor scenarios keep building up.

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
        n_warriors = len(environment.warriors)

        all_villagers = list(environment.warriors) + list(environment.farmers)
        n_villagers = len(all_villagers)

        # Start the assault when:
        #  - the Dragon was already attacked, or
        #  - we have a big enough war band and decent reserves, or
        #  - we built up the full 40-wheat reserve.
        if dragon_hp < 100 or wheat >= 40 or (n_warriors >= 3 and wheat >= 25):
            self.attack_started = True

        spawn_farmers = []
        spawn_warriors = []
        eaters = []
        farmers = []
        cave_goers = []

        for c in components:
            # Eat at >= 4 leaves a safe margin before starvation (6).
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
            # Travel takes 1 step: leave at >= 3 so they arrive with 4
            # and eat in the Village in time.
            if c.steps_since_meal >= 3:
                environment.assign_group(c, ids["village"])
            else:
                environment.assign_group(c, ids["attack"])
```