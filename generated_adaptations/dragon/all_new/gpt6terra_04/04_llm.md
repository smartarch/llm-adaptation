I removed the finishing-attack exception: villagers in the Cave now always return when their hunger reaches 4. To reduce delays, ready warriors can also reinforce an existing Cave attack without waiting for a larger group. The rest of the food and spawning policy remains similar to the tested version.

I haven’t run the updated strategy, so its test results and average win time remain to be verified.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        assignments = {}
        wheat = max(0, environment.farm.wheat)

        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        cave_villagers = [
            v for v in warriors + farmers if v.location == "Cave"
        ]

        # Reserve meals for villagers who should return from the Cave now.
        cave_meal_reserve = sum(
            1 for v in cave_villagers if v.steps_since_meal >= 4
        )

        # Feed the most urgent villagers first.
        urgent = sorted(
            (
                i for i, v in enumerate(villagers)
                if v.steps_since_meal >= 5
            ),
            key=lambda i: (-villagers[i].steps_since_meal, villagers[i].hp),
        )
        for i in urgent:
            if wheat >= 1:
                assignments[i] = "eat"
                wheat -= 1

        # Feed warriors early enough to make a useful Cave trip.
        early = sorted(
            (
                i for i, v in enumerate(villagers)
                if i not in assignments
                and (
                    v.steps_since_meal >= 4
                    or (v.role == "Warrior" and v.steps_since_meal >= 3)
                )
            ),
            key=lambda i: (
                -villagers[i].steps_since_meal,
                villagers[i].role != "Warrior",
                villagers[i].hp,
            ),
        )
        for i in early:
            if wheat > cave_meal_reserve:
                assignments[i] = "eat"
                wheat -= 1

        active_cave_warriors = sum(
            1 for v in warriors
            if v.location == "Cave" and v.steps_since_meal < 4
        )
        ready = [
            i for i, v in enumerate(villagers)
            if i not in assignments
            and v.role == "Warrior"
            and v.steps_since_meal <= 2
        ]
        ready.sort(
            key=lambda i: (-villagers[i].hp, villagers[i].steps_since_meal)
        )

        # Start with a group, but send reinforcements promptly once an
        # attack is already underway.
        should_send = bool(ready) and (
            active_cave_warriors > 0
            or len(ready) >= 3
            or environment.dragon.hp <= 12
            or step >= 8
        )
        if should_send:
            sent = 0
            for i in ready:
                # Keep someone in the Village when possible.
                if len(villagers) > 1 and sent >= len(villagers) - 1:
                    break
                assignments[i] = "cave"
                sent += 1

        # Late in the game, farmers can contribute damage as well.
        if step >= 22 or environment.dragon.hp <= 5:
            remaining_village = sum(
                1 for i in range(len(villagers))
                if assignments.get(i) != "cave"
            )
            for i, v in enumerate(villagers):
                if (
                    i not in assignments
                    and v.role == "Farmer"
                    and v.steps_since_meal <= 2
                    and (remaining_village > 1 or len(villagers) == 1)
                ):
                    assignments[i] = "cave"
                    remaining_village -= 1

        # Do not spend wheat needed for imminent meals on births.
        village_meal_reserve = sum(
            1 for i, v in enumerate(villagers)
            if assignments.get(i) not in ("eat", "cave")
            and v.steps_since_meal >= 3
        )
        reserve = cave_meal_reserve + village_meal_reserve + 2

        farmer_count = len(farmers)
        warrior_count = len(warriors)

        if step < 24:
            while True:
                pool = [
                    i for i in range(len(villagers))
                    if i not in assignments
                ]
                if len(pool) < 2:
                    break

                # Leave a farmer working when another pair is available.
                farm_keeper = next(
                    (i for i in pool if villagers[i].role == "Farmer"),
                    None,
                )
                if farm_keeper is not None and len(pool) >= 3:
                    pool.remove(farm_keeper)

                if farmer_count < 2:
                    group, cost = "spawn farmer", 10
                elif warrior_count < 8:
                    group, cost = "spawn warrior", 12
                else:
                    break

                if wheat - cost < reserve:
                    break

                pool.sort(
                    key=lambda i: (
                        villagers[i].role == "Farmer",
                        villagers[i].steps_since_meal,
                    )
                )
                for i in pool[:2]:
                    assignments[i] = group
                wheat -= cost

                if group == "spawn farmer":
                    farmer_count += 1
                else:
                    warrior_count += 1

        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments.get(i, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Moving takes a step, so return at hunger 4 and eat in the
            # Village before reaching six consecutive steps without food.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```