The key is to sustain attacks without letting the Cave force starve: send villagers back when they have missed four meals, then feed them promptly in the Village. Keep enough Farmers working to produce food, but use available villagers to spawn Warriors whenever wheat allows. Unlike the previous version, spawning does not require a reserve so large that it can block producing the first Warrior.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _value(component, name, default=0):
        value = getattr(component, name, default)
        return default if value is None else value

    @staticmethod
    def _is_farmer(component):
        return str(getattr(component, "role", "")).lower() == "farmer"

    @staticmethod
    def _population(environment):
        return len(getattr(environment, "warriors", []) or []) + len(
            getattr(environment, "farmers", []) or []
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        if not components:
            return

        wheat = max(0, self._value(environment.farm, "wheat", 0))
        population = max(1, self._population(environment))
        dragon_hp = max(0, self._value(environment.dragon, "hp", 0))
        warriors = [
            villager
            for villager in (getattr(environment, "warriors", []) or [])
            if self._value(villager, "hp", 0) > 0
        ]

        assignment = {}

        # Eat at age four, leaving time to travel back from the Cave and eat
        # before reaching the starvation threshold.
        hungry = sorted(
            (
                i for i, villager in enumerate(components)
                if self._value(villager, "steps_since_meal", 0) >= 4
            ),
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        for i in hungry[:int(wheat)]:
            assignment[i] = "eat"

        wheat_left = max(0, wheat - min(len(hungry), int(wheat)))
        free = [i for i in range(len(components)) if i not in assignment]

        # Farm enough to make food production meaningful, while leaving the
        # bulk of the population free to attack or create Warriors.
        farmer_indices = [i for i in free if self._is_farmer(components[i])]
        farm_target = min(len(farmer_indices), max(1, math.ceil(population / 5)))

        # Spawn Warriors as soon as practical, particularly when there are
        # none. Keep the cost threshold simple so a low initial wheat stock
        # does not indefinitely prevent the first Warrior from being created.
        should_spawn = (
            dragon_hp > 0
            and len(warriors) < 10
            and wheat_left >= 12
            and len(free) >= 2
        )

        if should_spawn:
            # Prefer using Warriors as spawn-group members, preserving Farmers
            # for food production. If there are no suitable alternatives,
            # spawning is still worthwhile for a Warrior-less force.
            candidates = sorted(
                free,
                key=lambda i: (
                    self._is_farmer(components[i]),
                    -self._value(components[i], "hp", 0),
                ),
            )

            # Usually leave the farming target intact, but do not let that
            # rule block a spawn when there are no Warriors yet.
            if len(warriors) == 0:
                spawn_candidates = candidates[:2]
            else:
                available_nonfarmers = [
                    i for i in candidates if not self._is_farmer(components[i])
                ]
                if len(available_nonfarmers) >= 2:
                    spawn_candidates = available_nonfarmers[:2]
                else:
                    protected_farmers = set(farmer_indices[:farm_target])
                    spawn_candidates = [
                        i for i in candidates if i not in protected_farmers
                    ][:2]

            if len(spawn_candidates) == 2:
                for i in spawn_candidates:
                    assignment[i] = "spawn warrior"

        # Assign remaining Farmers to the farm, up to the target workforce.
        still_free_farmers = [
            i for i in range(len(components))
            if i not in assignment and self._is_farmer(components[i])
        ]
        for i in still_free_farmers[:farm_target]:
            assignment[i] = "farm"

        # Everyone else moves toward the Cave; explicitly assign every villager.
        for i in range(len(components)):
            if i not in assignment:
                assignment[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            since_meal = self._value(component, "steps_since_meal", 0)

            # HP does not recover by retreating, so avoid unnecessary trips.
            # Return early enough to reach the Village and eat before starving.
            if hp <= 0 or since_meal >= 4:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```