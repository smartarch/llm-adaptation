The strategy builds a warrior force while farmers produce food, then sends warriors to attack in recurring trips. Warriors return to the Village before their sixth missed meal; villagers are reassigned every step, including those that continue farming or attacking. Wheat is reserved for meals before spawning.

The feeding requirement cannot be guaranteed from every possible state—for example, if a meal is due and no wheat is available. In that case, the strategy farms to recover food as quickly as possible.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp

        # A force of four can start fighting while additional warriors are
        # produced. Send a lone survivor, or attack late, rather than wait.
        launch = (
            len(warriors) >= 4
            or population == 1
            or step >= 22
            or dragon_hp <= 3 * len(warriors)
        )

        assignments = [None] * len(villagers)

        # Feed the most urgent villagers first. Warriors about to depart eat
        # early enough to have time for an attack and a return trip.
        meal_candidates = sorted(
            range(len(villagers)),
            key=lambda i: villagers[i].steps_since_meal,
            reverse=True,
        )
        for i in meal_candidates:
            villager = villagers[i]
            due = villager.steps_since_meal >= 5
            preparing_to_depart = (
                launch
                and villager.role == "Warrior"
                and villager.steps_since_meal >= 3
            )
            if due or preparing_to_depart:
                if wheat >= 1:
                    assignments[i] = "eat"
                    wheat -= 1
                else:
                    # With no available meal, produce wheat rather than
                    # dispatching or consuming resources on spawning.
                    assignments[i] = "farm"

        # A departing warrior needs enough time to attack and return to eat.
        for i, villager in enumerate(villagers):
            if (
                assignments[i] is None
                and launch
                and villager.role == "Warrior"
                and villager.steps_since_meal <= 2
            ):
                assignments[i] = "cave"

        # Keep a food reserve for the population, including cave villagers
        # who will need meals after returning.
        reserve = max(2, population)
        available = [
            i for i, assignment in enumerate(assignments)
            if assignment is None
        ]

        # Prefer using warriors as spawn parents: farmers are more productive
        # on the farm. Each pair can produce one villager.
        available.sort(key=lambda i: villagers[i].role != "Warrior")

        if not farmers and len(available) >= 2 and wheat >= 10 + reserve:
            for _ in range(2):
                assignments[available.pop(0)] = "spawn farmer"
            wheat -= 10

        # Stop producing warriors once the existing force is large enough
        # or the dragon is nearly dead.
        desired_warriors = 7
        new_warriors = 0
        while (
            len(available) >= 2
            and len(warriors) + new_warriors < desired_warriors
            and dragon_hp > 6 * (len(warriors) + new_warriors)
            and wheat >= 12 + reserve
            and step < 22
        ):
            for _ in range(2):
                assignments[available.pop(0)] = "spawn warrior"
            wheat -= 12
            new_warriors += 1

        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments[i] or "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Returning at four missed meals allows a meal in the Village
            # on the following step, before reaching six missed meals.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```