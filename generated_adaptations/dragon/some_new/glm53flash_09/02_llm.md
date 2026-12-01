**Strategy description**

- **Village:** Hungry villagers (`steps_since_meal >= 4`, so they can eat before the 6-step starvation limit) are sent to "eat" first. Then, if wheat is plentiful (≥ 25), two villagers are assigned to "spawn warrior" to grow the attack force (warriors give the best damage/food tradeoff for killing the dragon fast). Otherwise, warriors with enough food supply head to the "cave", while farmers stay and "farm" to keep the wheat income going (wheat is needed both for food and spawning). If wheat is low, everyone farms.
- **Cave:** Everyone "attacks" the dragon, except villagers who are at risk of starving (`steps_since_meal >= 4`) — they are sent back to the "village" so they arrive and can eat before starving (travel takes 1 step). This keeps the dragon under constant attack (avoiding regeneration) while keeping the force alive.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(WARRIOR := object, DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        spawn_assigned = 0
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                continue
            if wheat >= 25 and spawn_assigned < 2:
                environment.assign_group(c, "spawn warrior")
                spawn_assigned += 1
                wheat -= 6  # rough half-share of the cost, keeps pairs feasible
                continue
            if c.role == "Warrior" and wheat >= 15:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        attackers = 0
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
                attackers += 1
```

Note: the odd class-line above is unnecessary — here is the clean version:

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        spawn_assigned = 0
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                continue
            if wheat >= 25 and spawn_assigned < 2:
                environment.assign_group(c, "spawn warrior")
                spawn_assigned += 1
                wheat -= 6  # rough half-share of the cost, keeps pairs feasible
                continue
            if c.role == "Warrior" and wheat >= 15:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```