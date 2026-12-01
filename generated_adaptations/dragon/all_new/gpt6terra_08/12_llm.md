The best measured version averaged 23.3 steps. I’ll keep its food and movement rules but try a larger warrior target: the earlier cap can stop recruitment while the Dragon still has substantial health. This may shorten the fight, though extra spawning could also slow it down; the change needs simulation.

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

        due = [i for i, v in enumerate(villagers) if v.steps_since_meal >= 5]

        # If everyone needs food and none is available, produce wheat first.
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

        # Preserve a meal for each existing villager, counting assigned meals.
        reserve = max(0, population - len(due))
        warrior_target = min(
            10, max(2, (environment.dragon.hp + 8) // 9 + 3)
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

            if (
                small_population
                and spawn_group == "spawn warrior"
                and wheat_left - 12 < reserve
                and wheat_left - 10 >= reserve
            ):
                spawn_group, cost = "spawn farmer", 10

            if wheat_left - cost < reserve:
                break

            # Prefer free farmers for spawning, keeping warriors ready to fight.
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
                # Leave enough time for two attacks and the return journey.
                if villager.steps_since_meal <= 1:
                    assignments[i] = "cave"
                else:
                    own_reserved_meal = villager.steps_since_meal == 4
                    can_eat = wheat_left > 0 and (
                        wheat_left > urgent_meals
                        or (own_reserved_meal and wheat_left >= urgent_meals)
                    )
                    if can_eat:
                        assignments[i] = "eat"
                        wheat_left -= 1
                        if own_reserved_meal:
                            urgent_meals = max(0, urgent_meals - 1)
                    else:
                        assignments[i] = "farm"
            else:
                # A lone farmer cannot breed, so allow a last-resort attack.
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
            # Return at counter 4, then eat in the Village on the next step.
            group = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, group)
```