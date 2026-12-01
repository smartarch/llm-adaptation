The strategy maintains a farm, breeds warriors, and sends a small force to the Cave once enough warriors are ready. Villagers return from the Cave with time to eat before their sixth consecutive step without a meal. It also reserves wheat for imminent meals and accelerates attacks late in the game.

The meal requirement cannot be guaranteed from every possible state—for example, if insufficient wheat is available or a villager is already too hungry in the Cave. In those cases, the strategy prioritizes the most urgent meals.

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

        # These villagers should return now and eat on the next step.
        cave_meal_reserve = sum(
            1 for v in cave_villagers if v.steps_since_meal >= 4
        )

        # Feed villagers who cannot safely go another step without a meal.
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

        # Feed warriors early enough to make a safe Cave trip. Feed other
        # villagers a step early when there is enough wheat to do so.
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

        # Send a group rather than starting an isolated attack too early.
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
        ready.sort(key=lambda i: (-villagers[i].hp, villagers[i].steps_since_meal))

        should_send = (
            active_cave_warriors + len(ready) >= 3
            or (ready and environment.dragon.hp <= 12)
            or (ready and step >= 8)
        )
        if should_send:
            sent = 0
            for i in ready:
                # Keep at least one villager in the Village to support food
                # production, unless the Village has only one villager.
                if len(villagers) > 1 and sent >= len(villagers) - 1:
                    break
                assignments[i] = "cave"
                sent += 1

        # Near the end, farmers may also contribute damage. Keep at least
        # one villager in the Village when possible.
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

        # Reserve food for returning Cave villagers and hungry villagers
        # still in the Village before spending wheat on births.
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

                # Keep a farmer farming if there are enough other villagers
                # to form a spawning pair.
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

                # Prefer using warriors as spawners, leaving farmers to farm.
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
        villagers = list(components)

        # If this turn can finish the Dragon, villagers at hunger 4 can
        # safely join the attack instead of returning immediately.
        possible_damage = sum(
            (3 if v.role == "Warrior" else 1)
            for v in villagers
            if v.steps_since_meal <= 4
        )
        finishing_attack = possible_damage >= environment.dragon.hp

        for villager in villagers:
            if villager.steps_since_meal >= 4 and not (
                finishing_attack and villager.steps_since_meal == 4
            ):
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```