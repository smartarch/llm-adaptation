The larger warrior target did not improve the measured average. This experiment instead recruits more aggressively when at least three farmers are free: two spawn, while the third is explicitly kept farming. In that case only, it accepts a smaller wheat reserve, while still covering imminent meals. Small populations retain the previous reserve rule.

This is an untested tradeoff: faster recruitment may help, but a reduced buffer could hurt if food demand rises unexpectedly.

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
        reserve = max(0, population - len(due))

        # Include villagers likely to need food within the next two steps.
        imminent = sum(
            1
            for v in warriors + farmers
            if (
                v.location == "Village" and v.steps_since_meal == 4
            ) or (
                v.location == "Cave" and v.steps_since_meal >= 3
            )
        )

        warrior_target = min(
            8, max(2, (environment.dragon.hp + 8) // 9 + 2)
        )
        planned_warriors = len(warriors)
        planned_farmers = len(farmers)
        planned_population = population

        while len(available) >= 2 and step <= 27:
            small_population = planned_population < 5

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

            free_farmers = [
                i for i in available if villagers[i].role == "Farmer"
            ]
            discounted = (
                not small_population
                and len(free_farmers) >= 3
                and wheat_left - cost < reserve
                and wheat_left - cost >= max(
                    imminent + 1, (reserve + 1) // 2
                )
            )

            if wheat_left - cost < reserve and not discounted:
                break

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

            if discounted:
                # Keep the promised producer farming and avoid spending the
                # reduced buffer on another spawn this step.
                producer = next(
                    i for i in available if villagers[i].role == "Farmer"
                )
                available.remove(producer)
                assignments[producer] = "farm"
                break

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
                # A lone farmer cannot breed, so permit a last-resort attack.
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
            group = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, group)
```