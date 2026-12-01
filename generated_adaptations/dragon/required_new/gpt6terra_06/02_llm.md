The strategy builds a small warrior force while keeping wheat for meals, then sends warriors to the Cave. Cave villagers return when their meal counter reaches 4, leaving time to travel and eat before six consecutive missed meals. Farmers normally sustain the food supply; they attack as a fallback if no warriors remain.

This is a heuristic, not a guarantee: starvation can be unavoidable if there is insufficient wheat or an unfavorable starting state.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)

        # Default to productive work; overwrite this for other actions.
        actions = ["farm"] * len(villagers)
        wheat = max(0, environment.farm.wheat)

        # Feed those closest to starvation first. Feed warriors a step
        # earlier so they can make a useful trip to the Cave.
        meal_order = sorted(
            range(len(villagers)),
            key=lambda i: villagers[i].steps_since_meal,
            reverse=True,
        )
        for i in meal_order:
            v = villagers[i]
            meal_due = v.steps_since_meal >= 4
            preparing_warrior = (
                v.role == "Warrior" and v.steps_since_meal >= 3
            )
            if wheat >= 1 and (meal_due or preparing_warrior):
                actions[i] = "eat"
                wheat -= 1

        ready_warriors = [
            i for i, v in enumerate(villagers)
            if actions[i] == "farm"
            and v.role == "Warrior"
            and v.steps_since_meal <= 2
        ]
        cave_warriors = sum(
            1 for v in warriors if v.location == "Cave"
        )

        # Assemble a force before the first attack, unless time is short
        # or a small force can already finish the Dragon.
        launch = (
            cave_warriors > 0
            or len(warriors) >= 3
            or step >= 14
            or population <= 1
            or (
                ready_warriors
                and environment.dragon.hp <= 3 * len(ready_warriors)
            )
        )

        if launch:
            for i in ready_warriors:
                actions[i] = "cave"

        # If no warriors exist, farmers can still finish the game.
        if not warriors and (population <= 1 or step >= 20):
            for i, v in enumerate(villagers):
                if actions[i] == "farm" and v.steps_since_meal <= 2:
                    actions[i] = "cave"

        # Recruit using villagers who are not eating or departing.
        # Keep wheat in reserve for meals, including returning fighters.
        available = [
            i for i, action in enumerate(actions) if action == "farm"
        ]
        available.sort(
            key=lambda i: 0 if villagers[i].role == "Warrior" else 1
        )
        reserve = population

        if not farmers:
            spawn_group = "spawn farmer"
            cost = 10
            wanted = 1
        else:
            spawn_group = "spawn warrior"
            cost = 12
            wanted = max(0, 7 - len(warriors))

        pairs = min(
            wanted,
            len(available) // 2,
            max(0, (wheat - reserve) // cost),
        )
        for i in available[: 2 * pairs]:
            actions[i] = spawn_group

        # Explicitly assign every villager, including those continuing
        # to farm.
        for villager, group in zip(villagers, actions):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Moving consumes a step; return at age 4 so the villager
            # can eat in the Village at age 5.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```