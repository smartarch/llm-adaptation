The strategy keeps a small farming base in the Village, feeds the most hungry villagers whenever wheat is available, and uses surplus villagers to spawn Warriors. Warriors are sent to the Cave; villagers retreat before hunger or low health makes them ineffective or likely to die. Cave residents attack whenever they are healthy enough, helping avoid Dragon regeneration. Every component is explicitly assigned on each call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _value(component, name, default=0):
        return getattr(component, name, default)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        villagers = list(components)

        # Feed the hungriest villagers first, subject to the available wheat.
        hungry = sorted(
            (v for v in villagers if self._value(v, "steps_since_meal", 0) >= 4),
            key=lambda v: self._value(v, "steps_since_meal", 0),
            reverse=True,
        )
        eaters = set(id(v) for v in hungry[:wheat])
        for v in villagers:
            if id(v) in eaters:
                environment.assign_group(v, "eat")

        remaining = [v for v in villagers if id(v) not in eaters]
        farmers = [v for v in remaining if self._value(v, "role", "") == "Farmer"]

        # Keep up to two farmers in the Village to maintain food production.
        farm_reserve = set(id(v) for v in farmers[:2])

        # Use surplus villagers and wheat to grow the population. Prefer
        # Warriors, but replenish the farming base if it is too small.
        food_after_meals = max(0, wheat - len(eaters))
        all_farmers = list(getattr(environment, "farmers", []))
        farmer_count = len(all_farmers)
        spawn_role = "spawn farmer" if farmer_count < 2 else "spawn warrior"
        spawn_cost = 10 if spawn_role == "spawn farmer" else 12
        candidates = [v for v in remaining if id(v) not in farm_reserve]

        if len(candidates) >= 2 and food_after_meals >= spawn_cost + 4:
            # Prefer using Warriors for spawning so the farm reserve remains intact.
            candidates.sort(
                key=lambda v: self._value(v, "role", "") != "Warrior"
            )
            spawners = candidates[:2]
            for v in spawners:
                environment.assign_group(v, spawn_role)
            spawned_ids = set(id(v) for v in spawners)
        else:
            spawned_ids = set()

        dragon_hp = max(0, self._value(environment.dragon, "hp", 100))
        cave_has_attackers = any(
            getattr(v, "location", "") == "Cave"
            for group in (
                getattr(environment, "warriors", []),
                getattr(environment, "farmers", []),
            )
            for v in group
        )

        for v in remaining:
            if id(v) in spawned_ids:
                continue

            role = self._value(v, "role", "")
            if id(v) in farm_reserve:
                environment.assign_group(v, "farm")
            elif role == "Warrior":
                # Keep Warriors moving toward the Dragon rather than idle in town.
                environment.assign_group(v, "cave")
            elif dragon_hp <= 20 or not cave_has_attackers:
                # Farmers are useful as emergency attackers, but normally stay
                # in town to produce more wheat.
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = self._value(v, "steps_since_meal", 0)
            hp = self._value(v, "hp", 0)

            # Return early enough to travel to the Village and eat before
            # reaching the starvation threshold. Retreat critically weak
            # villagers to reduce the chance of losing them to the Dragon.
            if hunger >= 3 or hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```