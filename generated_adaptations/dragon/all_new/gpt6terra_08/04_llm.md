I’ve changed the strategy to use two available farmers for spawning when the population is small, while reserving one meal per existing villager. Warriors leave only when sufficiently recently fed to make two attacks before their planned return. As before, retaliation can prevent a warrior from surviving both attacks.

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

        # Feed villagers who would otherwise reach six consecutive steps
        # without a meal.
        due = [i for i, v in enumerate(villagers) if v.steps_since_meal >= 5]

        # If the store is empty and everyone needs food, produce wheat rather
        # than leaving the entire village unable to recover.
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

        # Meals already assigned count toward the one-meal-per-villager reserve.
        reserve = max(0, population - len(due))
        warrior_target = min(
            8, max(2, (environment.dragon.hp + 8) // 9 + 2)
        )
        planned_warriors = len(warriors)
        planned_population = population

        while len(available) >= 2 and step <= 27:
            small_population = planned_population < 5

            if not farmers:
                spawn_group, cost = "spawn farmer", 10
            elif planned_warriors < warrior_target or small_population:
                spawn_group, cost = "spawn warrior", 12
            else:
                break

            # With a small population, use an affordable farmer spawn if a
            # warrior would consume the meal reserve.
            if (
                small_population
                and spawn_group == "spawn warrior"
                and wheat_left - 12 < reserve
                and wheat_left - 10 >= reserve
            ):
                spawn_group, cost = "spawn farmer", 10

            if wheat_left - cost < reserve:
                break

            # In particular, use two free farmers when the population is small.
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
            if spawn_group == "spawn warrior":
                planned_warriors += 1

            # Reserve a meal for the new villager before another spawn.
            reserve += 1

        # Keep food available for villagers who will need it imminently.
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
                # A lone farmer cannot breed; allow them to attempt the fight.
                lone_attacker = population == 1 and not warriors
                late_attacker = step >= 26 and not warriors
                if (
                    (lone_attacker or late_attacker)
                    and villager.steps_since_meal <= 1
                ):
                    assignments[i] = "cave"
                else:
                    assignments[i] = "farm"

        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # At 4, travel back now and eat on the following step.
            group = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, group)
```