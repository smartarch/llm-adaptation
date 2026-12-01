This version prioritizes the first Warrior spawn, then uses available pairs of villagers to spawn Warriors in batches rather than limiting each spawn group to two people. It keeps only a small farming workforce, sends the rest toward the Cave, and has Cave villagers return with enough time to reach the Village and eat before starvation disables their attacks.

```py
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

        wheat = max(0, int(self._value(environment.farm, "wheat", 0)))
        warriors = [
            w for w in (getattr(environment, "warriors", []) or [])
            if self._value(w, "hp", 0) > 0
        ]
        population = max(1, self._population(environment))
        assignments = {}

        # Feed overdue villagers first. Keep enough wheat for a Warrior spawn
        # if no Warrior exists, unless doing so would leave a villager at the
        # starvation threshold unfed.
        hungry = sorted(
            (
                i for i, c in enumerate(components)
                if self._value(c, "steps_since_meal", 0) >= 4
            ),
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        urgent = [
            i for i in hungry
            if self._value(components[i], "steps_since_meal", 0) >= 5
        ]
        for i in urgent[:wheat]:
            assignments[i] = "eat"

        wheat_left = wheat - len(urgent[:wheat])
        can_start_warrior = len(warriors) == 0 and wheat_left >= 12

        for i in hungry:
            if i in assignments:
                continue
            if wheat_left > (12 if can_start_warrior else 0):
                assignments[i] = "eat"
                wheat_left -= 1

        available = [i for i in range(len(components)) if i not in assignments]

        # Farm enough to sustain meals and future spawns, but do not tie up
        # the whole population while the Dragon is alive.
        farmers = [i for i in available if self._is_farmer(components[i])]
        farm_target = 1 if farmers else 0
        if wheat_left < 6 and len(farmers) > 1:
            farm_target = 2

        # Spawn as many Warriors as the available villagers and wheat allow.
        # When there are no Warriors, reserve the first pair for a spawn even
        # if that means temporarily reducing farm work.
        spawn_budget = max(0, wheat_left // 12)
        if len(warriors) == 0 and wheat_left >= 12:
            spawn_budget = max(1, spawn_budget)

        spawn_group = []
        if spawn_budget > 0:
            # Prefer using non-Farmers so at least one Farmer can keep working.
            nonfarmers = [i for i in available if not self._is_farmer(components[i])]
            protected_farmers = set(farmers[:farm_target])
            spawn_pool = nonfarmers + [
                i for i in farmers if i not in protected_farmers
            ]

            # If this is the first Warrior spawn, use Farmers if necessary;
            # otherwise preserve one Farmer when possible.
            if len(warriors) == 0 and len(spawn_pool) < 2:
                spawn_pool = available[:]

            max_members = min(len(spawn_pool), 2 * spawn_budget)
            # An odd member does not contribute to another spawn, so assign
            # only complete pairs.
            max_members -= max_members % 2
            spawn_group = spawn_pool[:max_members]

        for i in spawn_group:
            assignments[i] = "spawn warrior"

        # Assign the planned farming workforce after deciding who will spawn.
        remaining_farmers = [
            i for i in range(len(components))
            if i not in assignments and self._is_farmer(components[i])
        ]
        for i in remaining_farmers[:farm_target]:
            assignments[i] = "farm"

        # All other villagers move to the Cave.
        for i in range(len(components)):
            if i not in assignments:
                assignments[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            since_meal = self._value(component, "steps_since_meal", 0)

            # Leave at four missed steps so there is time to travel to the
            # Village and eat before starvation makes attacks ineffective.
            if hp <= 0 or since_meal >= 4:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```