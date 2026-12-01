**Changes:**

- The seed=3 failure suggests the village economy collapsed (likely all farmers migrated into warriors, leaving nobody to produce wheat, so spawning stalled). Fix: keep the farmer population sustainable — spawn a farmer whenever the farmer count drops too low (before spending wheat on warriors), and only spawn warriors with the surplus.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        assigned = set()
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        farmers_total = len(environment.farmers)

        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")
            assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]

        # Reserve one meal per villager
        spendable = wheat - total_villagers

        # 1) Keep the economy alive: maintain at least 3 farmers
        if farmers_total < 3 and spendable >= 10 and len(farmers) >= 2:
            environment.assign_group(farmers[0], "spawn farmer")
            environment.assign_group(farmers[1], "spawn farmer")
            assigned.add(id(farmers[0]))
            assigned.add(id(farmers[1]))
            spendable -= 10
            farmers = farmers[2:]

        # 2) Spawn warriors with the surplus (they kill the Dragon)
        while len(farmers) >= 2 and spendable >= 12:
            environment.assign_group(farmers[0], "spawn warrior")
            environment.assign_group(farmers[1], "spawn warrior")
            assigned.add(id(farmers[0]))
            assigned.add(id(farmers[1]))
            spendable -= 12
            farmers = farmers[2:]

        for c in rest:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Travel takes 1 step: at 4 they must leave now to eat at 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```