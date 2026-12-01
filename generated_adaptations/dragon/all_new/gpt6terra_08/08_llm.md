I’ve removed the farmer assault: farmers stay in the Village, as the optional tests suggest. The policy otherwise returns to the faster previous approach, with one additional heuristic: stop spawning when existing cave warriors could plausibly finish the Dragon within two attacks, or late in the game when new warriors have little time to contribute.

This change has not been simulated here, so its effect on win time and test results remains to be verified.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        wheat = max(0, environment.farm.wheat)
        assignments = {}

        # Feed villagers before they reach six consecutive steps without food.
        due = [i for i, v in enumerate(villagers) if v.steps_since_meal >= 5]

        # When everyone needs food and the store is empty, make wheat first.
        if wheat == 0 and due and len(due) == len(villagers):
            producer = max(
                due,
                key=lambda i: (villagers[i].role == "Farmer", villagers[i].hp),
            )
            assignments[producer] = "farm"
            due.remove(producer)

        for i in due:
            assignments[i] = "eat"

        wheat_left = max(0, wheat - len(due))
        available = [i for i in range(len(villagers)) if i not in assignments]

        # Meals assigned above count toward the one-meal-per-villager reserve.
        reserve = max(0, population - len(due))
        dragon_hp = environment.dragon.hp
        warrior_target = min(8, max(2, (dragon_hp + 8) // 9 + 2))
        planned_warriors = len(warriors)
        planned_farmers = len(farmers)
        planned_population = population

        cave_warriors = sum(
            1
            for v in warriors
            if v.location == "Cave" and v.steps_since_meal <= 2
        )
        near_victory = cave_warriors > 0 and dragon_hp <= 6 * cave_warriors

        while len(available) >= 2:
            small_population = planned_population < 5

            # A small population should still breed when it has the food.
            # Otherwise, avoid spending actions on very late reinforcements.
            if not small_population:
                if near_victory or (step > 20 and planned_warriors > 0):
                    break
            if step > 27:
                break

            if planned_farmers == 0:
                spawn_group, cost = "spawn farmer", 10
            elif planned_warriors < warrior_target or small_population:
                spawn_group, cost = "spawn warrior", 12
            else:
                break

            if (
                small_population
                and spawn_group == "spawn warrior"
                and wheat_left - 12 < reserve
                and wheat_left - 10 >= reserve
            ):
                spawn_group, cost = "spawn farmer", 10

            if wheat_left - cost < reserve:
                break

            # Prefer two free farmers, particularly while population is small.
            available.sort(
                key=lambda i: (
                    villagers[i].role != "Farmer",
                    -villagers[i].steps_since_meal,
                )
            )
            pair = available[:2]
            del available[:2]
            for i in pair:
                assignments[i] = spawn_group

            wheat_left -= cost
            planned_population += 1
            reserve += 1
            if spawn_group == "spawn warrior":
                planned_warriors += 1
            else:
                planned_farmers += 1

        urgent_meals = sum(
            1
            for v in warriors + farmers
            if (
                v.location == "Village" and v.steps_since_meal == 4
            ) or (
                v.location == "Cave" and v.steps_since_meal >= 4
            )
        )

        for i, villager in enumerate(villagers):
            if i in assignments:
                continue

            if villager.role == "Warrior":
                # Depart fed enough to attack twice before returning.
                if villager.steps_since_meal <= 1:
                    assignments[i] = "cave"
                elif wheat_left > urgent_meals:
                    assignments[i] = "eat"
                    wheat_left -= 1
                    if villager.steps_since_meal == 4:
                        urgent_meals = max(0, urgent_meals - 1)
                else:
                    assignments[i] = "farm"
            else:
                assignments[i] = "farm"

        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return farmers to the Village if any are already in the Cave.
            # Warriors return at counter 4 and eat on the following step.
            if villager.role == "Farmer" or villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```