I’ve changed the spawning logic to use two available Farmers when the population is below five and there is enough wheat, including a food reserve. The strategy also commits Cave villagers to a finishing attack when their combined damage can kill the Dragon; otherwise, they return in time to eat.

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

        # A full meal reserve for those not already assigned to eat.
        meal_reserve = population - len(assignments)

        spawn_group = None
        spawn_pair = []

        # When the population is small, use two free farmers to rebuild it,
        # even if the Dragon is already damaged.
        if len(free_farmers) >= 2 and population < 5:
            if wheat >= 12 + meal_reserve:
                spawn_group = "spawn warrior"
            elif wheat >= 10 + meal_reserve:
                spawn_group = "spawn farmer"
            if spawn_group:
                spawn_pair = sorted(
                    free_farmers, key=lambda v: -v.steps_since_meal
                )[:2]

        # Otherwise use the original growth policy, reserving food for
        # villagers who will soon need to eat.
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
                # Keep a farmer free to farm when possible, but otherwise
                # prefer using farmers as the spawning pair.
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
        villagers = list(components)

        # Villagers at meal counter 4 can still contribute to a finishing
        # attack, although they would normally return to eat.
        finishing_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.steps_since_meal <= 4
        )
        can_finish = environment.dragon.hp <= finishing_damage

        for villager in villagers:
            if villager.steps_since_meal >= 4 and not (
                can_finish and villager.steps_since_meal == 4
            ):
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```