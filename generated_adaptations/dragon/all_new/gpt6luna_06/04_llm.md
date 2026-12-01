The main fixes are to limit spawning to pairs the available wheat can actually afford and to explicitly assign every villager on every call. The strategy also keeps Farmers in the Village, spawns a Farmer once when resources permit, and avoids repeatedly sending Warriors into the Cave just before they need to eat. Warriors that reach the Cave attack until they need to return for food.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._farmer_spawn_assigned = False

    @staticmethod
    def _value(component, attribute, default=0):
        return getattr(component, attribute, default)

    @staticmethod
    def _assign(environment, component, group_ids, name):
        group_id = next(group for group in group_ids if group == name)
        environment.assign_group(component, group_id)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(self._value(environment.farm, "wheat", 0)))
        dragon_hp = self._value(environment.dragon, "hp", 0)

        # Eat first, prioritizing those closest to starvation.
        hungry = sorted(
            (v for v in villagers
             if self._value(v, "steps_since_meal", 0) >= 4),
            key=lambda v: (
                -self._value(v, "steps_since_meal", 0),
                self._value(v, "hp", 0),
            ),
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in villagers if v not in eaters]
        wheat_after_meals = wheat - len(eaters)

        # Spawn only complete pairs, and never assign more pairs than the
        # current post-meal wheat can afford.
        if dragon_hp > 0 and len(remaining) >= 2 and step < 29:
            if not self._farmer_spawn_assigned:
                spawn_group = "spawn farmer"
                spawn_cost = 10
                max_pairs = 1
            else:
                spawn_group = "spawn warrior"
                spawn_cost = 12
                max_pairs = len(remaining) // 2

            affordable_pairs = wheat_after_meals // spawn_cost
            pairs_to_spawn = min(max_pairs, affordable_pairs)

            if pairs_to_spawn > 0:
                people_to_spawn = remaining[:2 * pairs_to_spawn]
                for villager in people_to_spawn:
                    self._assign(environment, villager, group_ids, spawn_group)
                remaining = remaining[2 * pairs_to_spawn:]

                if spawn_group == "spawn farmer":
                    self._farmer_spawn_assigned = True

        # Farmers stay in the Village. Send only well-fed Warriors to the
        # Cave, so they have time to attack before returning for their next meal.
        for villager in remaining:
            if dragon_hp <= 0:
                self._assign(environment, villager, group_ids, "farm")
            elif self._value(villager, "role", "") == "Warrior":
                age = self._value(villager, "steps_since_meal", 0)
                if age <= 2:
                    self._assign(environment, villager, group_ids, "cave")
                else:
                    self._assign(environment, villager, group_ids, "farm")
            else:
                self._assign(environment, villager, group_ids, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = self._value(environment.dragon, "hp", 0)

        for villager in components:
            if dragon_hp <= 0:
                self._assign(environment, villager, group_ids, "cave")
            elif self._value(villager, "role", "") != "Warrior":
                # Farmers are kept in the Village to produce food.
                self._assign(environment, villager, group_ids, "village")
            elif (
                self._value(villager, "steps_since_meal", 0) >= 4
                or self._value(villager, "hp", 0) <= 1
            ):
                # Leave time to travel back and eat before starvation.
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```