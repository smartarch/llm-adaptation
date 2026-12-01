The strategy builds an early warrior force while keeping farmers in the Village to supply food. Warriors eat before deployment and return from the Cave in time to eat again; healthy warriors attack rather than wait, limiting regeneration. Spawning stops as the deadline approaches or the Dragon nears death.

The feeding requirement cannot be guaranteed from every possible state—for example, if there is insufficient wheat or a villager is already stranded in the Cave too long. The strategy prioritizes meals due immediately and reserves wheat for upcoming meals.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        assignments = [None] * len(villagers)
        wheat = max(0, environment.farm.wheat)

        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        everyone = warriors + farmers

        # A villager at 5 consecutive missed meals must eat this step.
        due = sorted(
            (i for i, v in enumerate(villagers) if v.steps_since_meal >= 5),
            key=lambda i: -villagers[i].steps_since_meal,
        )
        for i in due:
            assignments[i] = "eat"
            wheat = max(0, wheat - 1)

        # Feed warriors early enough to make a useful Cave trip.
        # Keep a small reserve for villagers who will soon need meals.
        upcoming = sum(
            1 for v in everyone
            if 4 <= v.steps_since_meal < 5
        )
        for i, v in enumerate(villagers):
            if (
                assignments[i] is None
                and v.role == "Warrior"
                and v.steps_since_meal >= 3
                and wheat > upcoming
            ):
                assignments[i] = "eat"
                wheat -= 1
                if v.steps_since_meal >= 4:
                    upcoming -= 1

        # Spawn only when the current stock covers the cost and a food reserve.
        # Two available villagers are needed for each new villager.
        can_expand = step < 14 and environment.dragon.hp > 30
        future_meals = sum(
            1 for v in everyone if v.steps_since_meal >= 3
        )
        food_reserve = 2 + future_meals
        warrior_count = len(warriors)
        farmer_count = len(farmers)

        if can_expand:
            for _ in range(2):
                available = [
                    i for i, assignment in enumerate(assignments)
                    if assignment is None
                ]
                if len(available) < 2:
                    break

                if farmer_count == 0:
                    spawn_group, cost = "spawn farmer", 10
                elif warrior_count < 6:
                    spawn_group, cost = "spawn warrior", 12
                else:
                    break

                if wheat < cost + food_reserve:
                    break

                # Prefer using farmers for spawning so spare warriors can deploy.
                available.sort(
                    key=lambda i: (
                        villagers[i].role != "Farmer",
                        -villagers[i].steps_since_meal,
                    )
                )
                for i in available[:2]:
                    assignments[i] = spawn_group

                wheat -= cost
                if spawn_group == "spawn farmer":
                    farmer_count += 1
                else:
                    warrior_count += 1

        for i, v in enumerate(villagers):
            if assignments[i] is None:
                if v.role == "Warrior" and v.steps_since_meal <= 2:
                    assignments[i] = "cave"
                else:
                    assignments[i] = "farm"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)

        # If this turn can finish the Dragon, use everyone who can still
        # attack without reaching six missed meals during this step.
        finishing_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.steps_since_meal <= 4
        )
        can_finish = finishing_damage >= environment.dragon.hp

        for v in villagers:
            if can_finish and v.steps_since_meal <= 4:
                group = "attack"
            elif v.steps_since_meal >= 4:
                # Travel now, then eat in the Village on the next step.
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```