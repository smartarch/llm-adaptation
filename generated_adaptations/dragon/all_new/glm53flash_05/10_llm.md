**Changes:**

- The optional tests clearly indicate farmers should stay in the Village, so I removed the late-game "farmers to the Cave" logic.
- To still kill the Dragon fast, the strategy now continuously spawns warriors whenever wheat allows (keeping a meal reserve): a growing warrior force dealing 3 damage each quickly outpaces the Dragon's regeneration, while farmers supply the wheat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        assigned = set()
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)

        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")
            assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]

        # Reserve one meal per villager
        spendable = wheat - total_villagers

        # Spawn warriors continuously while affordable (they kill the Dragon)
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