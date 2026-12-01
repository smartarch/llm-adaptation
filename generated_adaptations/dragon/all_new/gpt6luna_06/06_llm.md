The remaining failure is caused by spawning down to zero wheat even though a villager is due to eat next turn. The update reserves wheat for imminent meals before assigning spawn groups; if there are villagers but none are imminently due, it still keeps a one-wheat minimum. This may delay a spawn slightly, but avoids spending food needed for the next meal.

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

        # Feed the hungriest villagers first.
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

        # Keep food for villagers likely to need a meal next turn. Always
        # retain at least one wheat while villagers remain, rather than
        # spending the final wheat on spawning.
        due_next_turn = sum(
            1 for v in remaining
            if self._value(v, "steps_since_meal", 0) >= 3
        )
        food_reserve = min(
            wheat_after_meals,
            max(1, due_next_turn) if remaining else 0,
        )

        # Spawn only complete pairs that can be paid for without using the
        # meal reserve.
        if dragon_hp > 0 and len(remaining) >= 2 and step < 29:
            if not self._farmer_spawn_assigned:
                spawn_group = "spawn farmer"
                spawn_cost = 10
                max_pairs = 1
            else:
                spawn_group = "spawn warrior"
                spawn_cost = 12
                max_pairs = len(remaining) // 2

            spendable_wheat = max(0, wheat_after_meals - food_reserve)
            pairs_to_spawn = min(
                max_pairs,
                spendable_wheat // spawn_cost,
            )

            if pairs_to_spawn:
                count = 2 * pairs_to_spawn
                for villager in remaining[:count]:
                    self._assign(environment, villager, group_ids, spawn_group)
                remaining = remaining[count:]

                if spawn_group == "spawn farmer":
                    self._farmer_spawn_assigned = True

        # Keep Farmers in the Village. Send well-fed Warriors to reinforce
        # the Cave; leave hungry Warriors in the Village to eat or farm.
        for villager in remaining:
            if dragon_hp <= 0:
                self._assign(environment, villager, group_ids, "farm")
            elif self._value(villager, "role", "") == "Warrior":
                if self._value(villager, "steps_since_meal", 0) <= 2:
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
                self._assign(environment, villager, group_ids, "village")
            elif (
                self._value(villager, "steps_since_meal", 0) >= 4
                or self._value(villager, "hp", 0) <= 1
            ):
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```