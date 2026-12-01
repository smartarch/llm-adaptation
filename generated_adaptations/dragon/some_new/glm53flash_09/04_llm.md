**Strategy changes**

- Implemented the optional-constraint hint: when there are fewer than 5 villagers and wheat covers a meal-reserve for everyone plus 10 for spawning, two free villagers (preferring farmers) are assigned to "spawn farmer" instead of farming.
- Warriors now go to the Cave whenever they're fed and there's a minimal food reserve, while farmers stay farming to sustain the economy. Hungry villagers eat first; villagers in the Cave commute back to the Village once `steps_since_meal >= 4` so they can eat before starving. This keeps the Dragon under continuous attack (no regeneration) while maintaining a growing food economy.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        all_villagers = len(environment.farmers) + len(environment.warriors)

        hungry = [c for c in components if c.steps_since_meal >= 4]
        free = [c for c in components if c.steps_since_meal < 4]

        for c in hungry:
            environment.assign_group(c, "eat")

        # Optional constraint: grow the population when small and wealthy enough.
        spawned = []
        if all_villagers < 5 and wheat >= all_villagers + 10:
            farmers_free = [c for c in free if c.role == "Farmer"]
            candidates = farmers_free if len(farmers_free) >= 2 else free
            spawned = candidates[:2]
            for c in spawned:
                environment.assign_group(c, "spawn farmer")
                wheat -= 10

        spawned_ids = {id(c) for c in spawned}
        for c in free:
            if id(c) in spawned_ids:
                continue
            if c.role == "Warrior" and wheat >= 5:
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