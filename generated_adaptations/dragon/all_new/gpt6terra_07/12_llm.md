I’ve increased the warrior target while the Dragon is still healthy, aiming to build a stronger attack force earlier. Farmers remain in the Village, and the tested meal and return deadlines are unchanged.

This is a heuristic change; its effect on win time and test results needs simulation.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._need_initial_farmer = None
        self._farmer_spawn_assigned = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.farmers) + list(environment.warriors)
        warriors = list(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        if self._need_initial_farmer is None:
            self._need_initial_farmer = not warriors

        assignments = ["farm"] * len(villagers)

        eating = set()
        for i, villager in enumerate(villagers):
            # Feed warriors before departure so their Cave trips last longer.
            meal_limit = 2 if villager.role == "Warrior" else 5
            if villager.steps_since_meal >= meal_limit:
                assignments[i] = "eat"
                eating.add(i)

        remaining_wheat = max(0, wheat - len(eating))
        food_reserve = max(0, len(all_villagers) - len(eating))

        available = [i for i in range(len(villagers)) if i not in eating]
        available.sort(
            key=lambda i: (
                villagers[i].role != "Farmer",
                villagers[i].steps_since_meal,
            )
        )

        # Expand food production in the no-initial-warriors opening.
        if (
            self._need_initial_farmer
            and not self._farmer_spawn_assigned
            and len(available) >= 2
            and remaining_wheat >= 10 + food_reserve
        ):
            for i in available[:2]:
                assignments[i] = "spawn farmer"
            available = available[2:]
            remaining_wheat -= 10
            self._farmer_spawn_assigned = True

        # Build a larger force earlier, while retaining a food reserve.
        target_warriors = min(12, max(1, math.ceil(dragon_hp / 5)))
        warriors_needed = max(0, target_warriors - len(warriors))
        affordable_spawns = max(0, (remaining_wheat - food_reserve) // 12)
        spawn_count = min(
            warriors_needed, len(available) // 2, affordable_spawns
        )

        for i in available[: 2 * spawn_count]:
            assignments[i] = "spawn warrior"

        # Keep enough villagers home to support further spawning.
        village_farmers = sum(v.role == "Farmer" for v in villagers)
        home_warriors_needed = 0
        if warriors_needed > spawn_count and dragon_hp > 18:
            home_warriors_needed = max(0, 2 - village_farmers)

        warriors_already_home = sum(
            villagers[i].role == "Warrior" and assignments[i] != "farm"
            for i in range(len(villagers))
        )

        for i, villager in enumerate(villagers):
            if villager.role != "Warrior" or assignments[i] != "farm":
                continue
            if warriors_already_home < home_warriors_needed:
                warriors_already_home += 1
            else:
                assignments[i] = "cave"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Travel takes one step, so return at four missed meals.
            if villager.role == "Farmer" or villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```