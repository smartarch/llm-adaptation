This version keeps the early spawning and meal safeguards, but adds a limited farmer assault once there are several warriors and enough food. It also switches to producing warriors after a farmer is planned when starting without farmers. These are heuristics; their effect on average win time needs simulation.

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

        # If everyone needs food and there is none, produce wheat first.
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

        # Reserve one meal per existing villager, counting meals already assigned.
        reserve = max(0, population - len(due))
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

            if wheat_left - cost < reserve:
                break

            # Prefer free farmers as the spawning pair.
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

        # Once the fight is underway, send one spare farmer to add damage,
        # but keep another free farmer in the village producing food.
        free_farmers = [
            i
            for i, v in enumerate(villagers)
            if i not in assignments and v.role == "Farmer"
        ]
        cave_farmers = sum(1 for v in farmers if v.location == "Cave")
        farmer_volunteer = None
        if (
            len(free_farmers) >= 2
            and cave_farmers == 0
            and len(warriors) >= 3
            and wheat_left >= population + 4
            and environment.dragon.hp <= 15 * len(warriors) + 4
        ):
            farmer_volunteer = min(
                free_farmers, key=lambda i: villagers[i].steps_since_meal
            )

        for i, villager in enumerate(villagers):
            if i in assignments:
                continue

            if villager.role == "Warrior":
                # A departure at counter 0 or 1 leaves time for two attacks
                # and the return journey before the next required meal.
                if villager.steps_since_meal <= 1:
                    assignments[i] = "cave"
                elif wheat_left > urgent_meals:
                    assignments[i] = "eat"
                    wheat_left -= 1
                    if villager.steps_since_meal == 4:
                        urgent_meals = max(0, urgent_meals - 1)
                else:
                    assignments[i] = "farm"

            elif i == farmer_volunteer:
                if villager.steps_since_meal <= 1:
                    assignments[i] = "cave"
                elif wheat_left > urgent_meals + population:
                    assignments[i] = "eat"
                    wheat_left -= 1
                    if villager.steps_since_meal == 4:
                        urgent_meals = max(0, urgent_meals - 1)
                else:
                    assignments[i] = "farm"

            else:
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
            # Travel at counter 4, then eat in the village on the next step.
            group = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, group)
```