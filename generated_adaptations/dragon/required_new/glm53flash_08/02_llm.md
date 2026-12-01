## Strategy Description

The core idea is to balance economy (wheat) with military pressure (damage to the Dragon):

1. **Eating first**: Any villager with `steps_since_meal >= 5` is assigned to "eat" — this guarantees nobody ever starves (they eat on the 5th step, before the 6th-step starvation penalty).

2. **Economy phase**: Early on, spare villagers farm. When wheat is comfortable (buffer kept for meals), pairs of villagers are assigned to "spawn farmer" until we have ~6 farmers, then to "spawn warrior" to build an army.

3. **Attack phase**: Warriors with a fresh meal (`steps_since_meal <= 1`) and enough wheat secured for their return meal are sent to the Cave. This staggers warriors so that (with several warriors) the Dragon is attacked nearly every step — important because it regenerates 5 HP whenever nobody attacks.

4. **In the Cave**: A villager attacks while rested (`steps_since_meal < 4`). At `steps_since_meal >= 4` it heads back to the Village so it can eat on time (travel takes one step, eat on the 5th step). Starving or badly wounded villagers are always sent home.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_farmers = sum(1 for f in environment.farmers)
        n_warriors = sum(1 for w in environment.warriors)

        eaters = []
        workers = []
        for c in components:
            if c.steps_since_meal >= 5:
                eaters.append(c)
            else:
                workers.append(c)

        # 1) Everyone who is about to starve eats.
        for c in eaters:
            environment.assign_group(c, "eat")

        remaining = list(workers)

        # 2) Spawning: farmers first (to build the economy), then warriors.
        spawn_budget = wheat - 15  # keep a buffer for meals
        while spawn_budget >= 10 and n_farmers < 6 and len(remaining) >= 2:
            a, b = remaining.pop(0), remaining.pop(0)
            environment.assign_group(a, "spawn farmer")
            environment.assign_group(b, "spawn farmer")
            spawn_budget -= 10
            n_farmers += 1

        while spawn_budget >= 24 and n_warriors < 10 and len(remaining) >= 2:
            a, b = remaining.pop(0), remaining.pop(0)
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            spawn_budget -= 24
            n_warriors += 1

        # 3) Send freshly-fed warriors to the Cave (they can afford one
        #    travel step and still eat back in time).
        for c in remaining:
            if (c.role == "Warrior" and c.steps_since_meal <= 1
                    and c.hp >= 4 and wheat >= 12):
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Return home in time to eat in the Village (travel = 1 step,
            # so leaving at 4 allows eating on step 5).
            if c.steps_since_meal >= 4 or c.hp <= 1 or c.role == "Farmer":
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```