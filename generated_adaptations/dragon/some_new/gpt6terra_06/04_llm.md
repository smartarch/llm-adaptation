I removed the lethal-attack exception: Cave villagers now always return when their meal counter reaches 4. To start dealing damage sooner, the strategy deploys warriors once three are available, or two after step 7, while continuing recruitment and reserving wheat for meals.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    TARGET_WARRIORS = 8

    @staticmethod
    def _population(environment):
        return list(environment.warriors), list(environment.farmers)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors, farmers = self._population(environment)
        population = len(warriors) + len(farmers)

        assignments = ["farm"] * len(villagers)
        wheat = max(0, int(environment.farm.wheat))

        cave_warriors = sum(
            1 for warrior in warriors if warrior.location == "Cave"
        )
        attack_active = (
            len(warriors) >= 3
            or (step >= 7 and len(warriors) >= 2)
            or cave_warriors > 0
        )

        # Feed the most urgent villagers first, using only current wheat.
        urgent = sorted(
            (
                i for i, villager in enumerate(villagers)
                if villager.steps_since_meal >= 5
            ),
            key=lambda i: (-villagers[i].steps_since_meal, villagers[i].hp),
        )
        for i in urgent:
            if wheat <= 0:
                break
            assignments[i] = "eat"
            wheat -= 1

        if attack_active:
            # Give warriors a fresh meal before deployment when needed.
            refresh = sorted(
                (
                    i for i, villager in enumerate(villagers)
                    if assignments[i] == "farm"
                    and villager.role == "Warrior"
                    and villager.steps_since_meal >= 3
                ),
                key=lambda i: -villagers[i].steps_since_meal,
            )
            for i in refresh:
                if wheat <= 0:
                    break
                assignments[i] = "eat"
                wheat -= 1

            ready = sorted(
                (
                    i for i, villager in enumerate(villagers)
                    if assignments[i] == "farm"
                    and villager.role == "Warrior"
                    and villager.steps_since_meal <= 2
                ),
                key=lambda i: (villagers[i].steps_since_meal, -villagers[i].hp),
            )

            # Stagger departures and retain villagers for farming and spawning.
            departure_limit = min(2, max(0, len(villagers) - 2))
            for i in ready[:departure_limit]:
                assignments[i] = "cave"

        # Reserve food for the population, including returning fighters.
        reserve = population
        needed = max(0, self.TARGET_WARRIORS - len(warriors))
        spawn_pairs = min(needed, 2, max(0, (wheat - reserve) // 12))

        # Use lower-yield farm workers as parents first.
        available = sorted(
            (i for i in range(len(villagers)) if assignments[i] == "farm"),
            key=lambda i: (
                0 if villagers[i].role == "Warrior" else 1,
                villagers[i].steps_since_meal,
            ),
        )
        spawn_pairs = min(spawn_pairs, len(available) // 2)
        for i in available[: 2 * spawn_pairs]:
            assignments[i] = "spawn warrior"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Travel now so the villager can eat on the next step.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```