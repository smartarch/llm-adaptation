Build warriors while keeping enough wheat for meals, then send fed warriors to attack. Cave villagers return when their meal counter reaches 4, leaving a travel step before eating. The policy reassigns everyone on every call and uses current wheat—not anticipated farm production—to budget spawning.

The meal requirement cannot be guaranteed from every possible starting state: for example, there may already be too little wheat for villagers who must eat immediately. Dragon retaliation also makes victory probabilistic.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        wheat = max(0, environment.farm.wheat)

        # Use indices rather than components as keys: components may be unhashable.
        assignments = {}
        due = [i for i, v in enumerate(villagers) if v.steps_since_meal >= 5]

        # If nobody can farm and the store is empty, someone must produce food;
        # otherwise everyone could remain stuck trying to eat nonexistent wheat.
        if wheat == 0 and due and len(due) == len(villagers):
            producer = max(
                due, key=lambda i: (villagers[i].role == "Farmer", villagers[i].hp)
            )
            assignments[producer] = "farm"
            due.remove(producer)

        for i in due:
            assignments[i] = "eat"
        wheat_left = max(0, wheat - len(due))

        available = [i for i in range(len(villagers)) if i not in assignments]

        # Keep a food buffer rather than assuming farming happens before spawning.
        reserve = population + 1
        dragon_hp = environment.dragon.hp
        warrior_target = min(8, max(2, (dragon_hp + 8) // 9 + 2))

        if step <= 23 and len(available) >= 2:
            if not farmers:
                spawn_group, cost, wanted = "spawn farmer", 10, 1
            else:
                spawn_group, cost = "spawn warrior", 12
                wanted = max(0, warrior_target - len(warriors))

            pairs = min(
                wanted,
                len(available) // 2,
                max(0, wheat_left - reserve) // cost,
            )
            if pairs:
                # Prefer using warriors who would soon need a meal; preserve
                # productive farmers for farming when there is a choice.
                available.sort(
                    key=lambda i: (
                        villagers[i].role == "Farmer",
                        -villagers[i].steps_since_meal,
                    )
                )
                for i in available[: 2 * pairs]:
                    assignments[i] = spawn_group
                wheat_left -= pairs * cost

        # Reserve food for villagers approaching their next meal, including
        # those currently returning from the cave.
        upcoming_meals = sum(
            1
            for v in warriors + farmers
            if (
                v.location == "Village" and v.steps_since_meal >= 4
            ) or (
                v.location == "Cave" and v.steps_since_meal >= 3
            )
        )

        for i, v in enumerate(villagers):
            if i in assignments:
                continue

            if v.role == "Warrior":
                if v.steps_since_meal <= 2:
                    assignments[i] = "cave"
                elif wheat_left > upcoming_meals:
                    assignments[i] = "eat"
                    wheat_left -= 1
                else:
                    assignments[i] = "farm"
            else:
                # Farmers normally support the economy. If there is no viable
                # breeding population, a lone farmer can still attempt combat.
                lone_attacker = population == 1 and not warriors and wheat_left >= 2
                late_attacker = step >= 26 and not warriors
                if (lone_attacker or late_attacker) and v.steps_since_meal <= 2:
                    assignments[i] = "cave"
                else:
                    assignments[i] = "farm"

        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Returning at 4 permits one travel step followed by a meal.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```