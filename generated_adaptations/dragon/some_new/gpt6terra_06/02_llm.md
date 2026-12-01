Build a wheat reserve and recruit warriors, then send them to the Cave in staggered groups. Cave villagers return before they would miss their sixth meal; Village villagers eat before deploying if they need a fresher meal. Recruitment continues while the attack is underway.

The feeding rule is only achievable when enough wheat and travel time are available; an already-starving villager or an initial food shortage may make it impossible. Dragon retaliation also makes victory uncertain.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    TARGET_WARRIORS = 8

    @staticmethod
    def _population(environment):
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        return warriors, farmers

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors, farmers = self._population(environment)
        population = len(warriors) + len(farmers)

        # Default assignment also explicitly reassigns villagers who keep farming.
        assignments = ["farm"] * len(villagers)
        wheat = max(0, int(environment.farm.wheat))

        cave_warriors = sum(
            1 for warrior in warriors if warrior.location == "Cave"
        )
        attack_active = (
            len(warriors) >= 4
            or (step >= 10 and len(warriors) >= 3)
            or cave_warriors > 0
        )

        # Feed those closest to starvation first. Never assume this step's
        # farming proceeds are already available.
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
            # Refresh warriors before departure so they can attack for
            # multiple steps before needing to return.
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

            # Keep two villagers in the Village when possible, and stagger
            # departures so the whole army does not return to eat at once.
            departure_limit = min(2, max(0, len(villagers) - 2))
            for i in ready[:departure_limit]:
                assignments[i] = "cave"

        # Keep enough wheat for upcoming meals, including returning fighters.
        reserve = population
        needed = max(0, self.TARGET_WARRIORS - len(warriors))
        spawn_pairs = min(needed, 2, max(0, (wheat - reserve) // 12))

        # Prefer using low-yield workers as parents; each pair produces
        # one warrior and remains in the Village.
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
        villagers = list(components)

        # If this turn can kill the Dragon, attack with everyone who is
        # still fed, even if they would otherwise need to leave now.
        potential_damage = sum(
            3 if villager.role == "Warrior" else 1
            for villager in villagers
            if villager.steps_since_meal <= 4
        )
        lethal = potential_damage >= environment.dragon.hp

        for villager in villagers:
            if lethal and villager.steps_since_meal <= 4:
                group = "attack"
            elif villager.steps_since_meal >= 4:
                # Travel now, then eat in the Village on the next step.
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```