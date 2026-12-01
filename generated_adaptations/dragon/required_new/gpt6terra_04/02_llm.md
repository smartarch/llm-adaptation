The strategy builds a small warrior force, then sends fed warriors to attack continuously. Cave villagers return before their next missed meal would cause starvation; village villagers eat before other actions when needed. Farmers normally support spawning and feeding, but join the attack near the deadline.

Food shortages, unfavorable starting conditions, and random dragon attacks can still make the feeding requirement or victory impossible.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._launched = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = warriors + farmers

        # Continue the offensive once anyone has reached the cave.
        if any(v.location == "Cave" for v in population):
            self._launched = True

        launch = self._launched or len(warriors) >= 4 or step >= 9
        if len(population) <= 2 and step >= 5:
            launch = True

        late = step >= 23
        wheat = environment.farm.wheat
        assignments = [None] * len(villagers)

        # Prioritize the hungriest villagers. Feed prospective attackers
        # earlier so they have enough time to travel and fight.
        meal_candidates = [
            i for i, v in enumerate(villagers)
            if v.steps_since_meal >= 4
            or (
                v.steps_since_meal >= 3
                and ((v.role == "Warrior" and launch) or late)
            )
        ]
        meal_candidates.sort(
            key=lambda i: villagers[i].steps_since_meal, reverse=True
        )
        for i in meal_candidates:
            if wheat >= 1:
                assignments[i] = "eat"
                wheat -= 1

        # Send only villagers who can reach the cave, attack, and return
        # in time to eat. Hungry villagers who could not eat stay to farm.
        for i, v in enumerate(villagers):
            if assignments[i] is not None or v.steps_since_meal > 2:
                continue
            if (v.role == "Warrior" and launch) or late:
                assignments[i] = "cave"
                self._launched = True

        # Produce at most one warrior per step, keeping a food reserve.
        # Prefer using warriors as parents so farmers can keep farming.
        available = [
            i for i, v in enumerate(villagers)
            if assignments[i] is None and v.steps_since_meal < 4
        ]
        available.sort(
            key=lambda i: (
                villagers[i].role != "Warrior",
                villagers[i].steps_since_meal,
            )
        )
        food_reserve = len(population) + 1
        if (
            not late
            and len(warriors) < 5
            and len(available) >= 2
            and wheat >= 12 + food_reserve
        ):
            for i in available[:2]:
                assignments[i] = "spawn warrior"

        # Explicitly assign every remaining villager.
        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments[i] or "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if villagers:
            self._launched = True

        for villager in villagers:
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```