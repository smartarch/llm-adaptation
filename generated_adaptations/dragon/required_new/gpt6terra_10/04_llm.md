The revised strategy builds a larger force before launching, then sends fed warriors in repeated attack waves. Villagers leave the Cave at three missed meals, so they can return and eat before starvation. Village assignments reserve wheat for meals and continue producing reinforcements when resources permit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._launched = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        everyone = warriors + farmers

        assignments = [None] * len(villagers)
        wheat = max(0, environment.farm.wheat)

        # Build an initial force, but do not wait indefinitely for it.
        if (
            len(warriors) >= 8
            or step >= 10
            or environment.dragon.hp < 100
        ):
            self._launched = True

        # Feed villagers before their sixth consecutive missed meal.
        due = sorted(
            (i for i, v in enumerate(villagers) if v.steps_since_meal >= 4),
            key=lambda i: -villagers[i].steps_since_meal,
        )
        for i in due:
            assignments[i] = "eat"
            wheat = max(0, wheat - 1)

        # A deployed warrior should start its trip freshly fed.
        if self._launched:
            for i, v in enumerate(villagers):
                if assignments[i] is not None or v.role != "Warrior":
                    continue
                if v.steps_since_meal == 0:
                    assignments[i] = "cave"
                elif wheat > 0:
                    assignments[i] = "eat"
                    wheat -= 1
                else:
                    assignments[i] = "farm"

        # Keep enough food for the next round of meals, including returning
        # Cave villagers. Spawn at most two villagers per step.
        reserve = max(
            len(everyone),
            2 + sum(1 for v in everyone if v.steps_since_meal >= 3),
        )

        if step < 20 and environment.dragon.hp > 20:
            for _ in range(2):
                available = [
                    i for i, group in enumerate(assignments)
                    if group is None
                ]
                if len(available) < 2:
                    break

                if len(farmers) < 2 and step < 7:
                    group, cost = "spawn farmer", 10
                elif len(warriors) < 14:
                    group, cost = "spawn warrior", 12
                else:
                    break

                if wheat < cost + reserve:
                    break

                # Before launch, use lower-yield warriors as spawn workers.
                # After launch, deployed warriors have already been assigned.
                available.sort(
                    key=lambda i: (
                        villagers[i].role != "Warrior",
                        -villagers[i].steps_since_meal,
                    )
                )
                for i in available[:2]:
                    assignments[i] = group

                wheat -= cost
                if group == "spawn farmer":
                    farmers.append(None)
                else:
                    warriors.append(None)

        # Everyone not otherwise assigned produces food.
        for i in range(len(villagers)):
            if assignments[i] is None:
                assignments[i] = "farm"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if villager.steps_since_meal >= 3:
                # Moving takes a step; eat after arriving in the Village.
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```