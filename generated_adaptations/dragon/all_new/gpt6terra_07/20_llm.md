The previous change did not improve the measured average, so this experiment targets a different bottleneck: when wheat is low and warriors are already attacking, it uses one available warrior instead of a farmer in a spawn pair. That leaves a farmer free to produce more wheat, at the cost of delaying that warrior’s departure.

The food reserve and meal deadlines are unchanged. This trade-off has not yet been evaluated in simulation.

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

        # Preserve the no-initial-warriors opening.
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

        spawn_workers = available[: 2 * spawn_count]
        spare_workers = available[2 * spawn_count :]
        remaining_wheat -= 12 * spawn_count

        # If the Cave already has sustained attackers and wheat will be
        # tight, substitute one warrior for one farmer in the spawn group.
        # The freed farmer can farm instead of spawning this step.
        cave_attackers = sum(
            warrior.location == "Cave" and warrior.steps_since_meal <= 2
            for warrior in warriors
        )
        if (
            spawn_count > 0
            and cave_attackers >= 2
            and remaining_wheat < food_reserve + 12
        ):
            farmer_slot = next(
                (
                    j for j, i in enumerate(spawn_workers)
                    if villagers[i].role == "Farmer"
                ),
                None,
            )
            warrior_slot = next(
                (
                    j for j, i in enumerate(spare_workers)
                    if villagers[i].role == "Warrior"
                    and villagers[i].steps_since_meal >= 1
                ),
                None,
            )
            if farmer_slot is not None and warrior_slot is not None:
                spawn_workers[farmer_slot], spare_workers[warrior_slot] = (
                    spare_workers[warrior_slot],
                    spawn_workers[farmer_slot],
                )

        for i in spawn_workers:
            assignments[i] = "spawn warrior"

        # An additional early farmer is considered only after allocating
        # the warrior spawns already affordable this step.
        if (
            not self._need_initial_farmer
            and not self._farmer_spawn_assigned
            and step <= 8
            and dragon_hp >= 70
            and len(farmers) <= 3
            and spawn_count > 0
            and len(spare_workers) >= 2
            and remaining_wheat >= 10 + food_reserve
        ):
            for i in spare_workers[:2]:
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