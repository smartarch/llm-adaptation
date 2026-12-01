The failing tests come from the finishing-attack exception: Cave villagers must return when their meal counter reaches 4, even if they could kill the Dragon. I’ve removed that exception and retained the spawning changes that passed the optional tests. This may cost some speed, but preserves the feeding requirement. The revised version has not been re-evaluated here.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        population = len(farmers) + len(warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        assignments = {}

        # Feed urgent villagers first.
        urgent = sorted(
            (v for v in villagers if v.steps_since_meal >= 5),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in urgent:
            if wheat >= 1:
                assignments[id(villager)] = "eat"
                wheat -= 1

        # Feed warriors before departure so they can make productive trips.
        for villager in villagers:
            if (
                id(villager) not in assignments
                and villager.role == "Warrior"
                and villager.steps_since_meal >= 2
                and wheat >= 1
            ):
                assignments[id(villager)] = "eat"
                wheat -= 1

        available = [v for v in villagers if id(v) not in assignments]
        free_farmers = [v for v in available if v.role == "Farmer"]

        # Reserve one meal for each villager not already assigned to eat.
        meal_reserve = population - len(assignments)
        spawn_group = None
        spawn_pair = []

        # Rebuild small populations using two free farmers.
        if len(free_farmers) >= 2 and population < 5:
            if wheat >= 12 + meal_reserve:
                spawn_group = "spawn warrior"
            elif wheat >= 10 + meal_reserve:
                spawn_group = "spawn farmer"
            if spawn_group:
                spawn_pair = sorted(
                    free_farmers, key=lambda v: -v.steps_since_meal
                )[:2]

        # Otherwise, grow the workforce when affordable and useful.
        if not spawn_group and len(available) >= 2 and dragon_hp > 0:
            reserve = sum(
                1 for v in available if v.steps_since_meal >= 4
            )
            reserve += sum(
                1
                for v in farmers + warriors
                if v.location == "Cave" and v.steps_since_meal >= 3
            )

            cost = 0
            if not farmers:
                spawn_group, cost = "spawn farmer", 10
            elif (
                len(farmers) == 1
                and 2 <= len(warriors) < 4
                and dragon_hp > 70
            ):
                spawn_group, cost = "spawn farmer", 10
            elif (
                len(warriors) < 5
                and (not warriors or dragon_hp > 6 * len(warriors))
            ):
                spawn_group, cost = "spawn warrior", 12

            if spawn_group and wheat - reserve >= cost:
                keeper = None
                if len(available) >= 3:
                    keeper = max(
                        available,
                        key=lambda v: (
                            v.role == "Farmer",
                            -v.steps_since_meal,
                        ),
                    )
                candidates = [v for v in available if v is not keeper]
                candidates.sort(
                    key=lambda v: (
                        v.role != "Farmer",
                        -v.steps_since_meal,
                    )
                )
                spawn_pair = candidates[:2]
            else:
                spawn_group = None

        if spawn_group:
            for villager in spawn_pair:
                assignments[id(villager)] = spawn_group

        remaining = [v for v in villagers if id(v) not in assignments]
        keeper = None
        if remaining:
            keeper = max(
                remaining,
                key=lambda v: (v.role == "Farmer", -v.steps_since_meal),
            )

        for villager in remaining:
            if (
                villager.role == "Warrior"
                and villager.steps_since_meal <= 1
                and (
                    villager is not keeper
                    or (len(remaining) == 1 and farmers)
                )
            ):
                assignments[id(villager)] = "cave"
            else:
                assignments[id(villager)] = "farm"

        for villager in villagers:
            environment.assign_group(villager, assignments[id(villager)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return at 4 so the villager can eat on the following step.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```