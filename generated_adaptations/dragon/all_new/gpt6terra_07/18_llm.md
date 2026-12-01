I’ve retained the tested 23.3-step strategy and added an early economy experiment: when there are at most three farmers, the strategy may spawn one extra farmer **alongside** warrior spawning, but only if spare villagers and wheat remain after the planned warrior spawns. The aim is to accelerate later warrior production without delaying a spawn that is already affordable.

This change has not yet been tested; the extra farmer’s cost and the workers used to spawn it may outweigh its benefit.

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
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        all_villagers = farmers + warriors
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        if self._need_initial_farmer is None:
            self._need_initial_farmer = not warriors

        assignments = ["farm"] * len(villagers)
        eating = set()

        for i, villager in enumerate(villagers):
            if villager.role == "Warrior":
                meal_limit = 3 if dragon_hp <= 18 else 2
            else:
                meal_limit = 5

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

        # Preserve the tested opening for games without initial warriors.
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

        target_warriors = min(12, max(1, math.ceil(dragon_hp / 5)))
        warriors_needed = max(0, target_warriors - len(warriors))
        affordable_spawns = max(0, (remaining_wheat - food_reserve) // 12)
        spawn_count = min(
            warriors_needed, len(available) // 2, affordable_spawns
        )

        for i in available[: 2 * spawn_count]:
            assignments[i] = "spawn warrior"

        remaining_wheat -= 12 * spawn_count
        available = available[2 * spawn_count :]

        # Invest in one extra farmer only when it does not displace a
        # warrior spawn planned for this step.
        if (
            not self._need_initial_farmer
            and not self._farmer_spawn_assigned
            and step <= 8
            and dragon_hp >= 70
            and len(farmers) <= 3
            and spawn_count > 0
            and len(available) >= 2
            and remaining_wheat >= 10 + food_reserve
        ):
            for i in available[:2]:
                assignments[i] = "spawn farmer"
            self._farmer_spawn_assigned = True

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
            if villager.role == "Farmer" or villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```