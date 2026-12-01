The earlier versions could leave the Cave without an attacker or spend too many turns spawning. This version prioritizes keeping attacks going: it sends a minimal farming workforce, feeds villagers before they approach starvation, and only spawns Warriors when there is already a Cave force and plenty of wheat. Cave returns are staggered, and hunger-based withdrawals leave time to travel home and eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._cohorts = {}

    def _return_threshold(self, component):
        key = id(component)
        if key not in self._cohorts:
            self._cohorts[key] = len(self._cohorts) % 2
        return 3 if self._cohorts[key] == 0 else 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        population = len(environment.warriors) + len(environment.farmers)
        dragon_hp = getattr(environment.dragon, "hp", 0)
        assignments = {}

        # Eat before leaving or performing any other action. Sorting ensures
        # the hungriest, most vulnerable villagers get scarce meals first.
        due = sorted(
            (c for c in components
             if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        for c in due[:wheat]:
            assignments[id(c)] = "eat"

        available = [c for c in components if id(c) not in assignments]
        farmers = [
            c for c in available if getattr(c, "role", "") == "Farmer"
        ]

        # Keep one Farmer producing food whenever possible. If reserves are
        # critically low, use every available Farmer for production.
        if wheat < max(3, population):
            workers = farmers
        else:
            workers = farmers[:1]

        for c in workers:
            assignments[id(c)] = "farm"

        # If wheat is unavailable, keep anyone already at the starvation
        # threshold in the Village; farming may make food available next turn.
        for c in available:
            if (
                id(c) not in assignments
                and getattr(c, "steps_since_meal", 0) >= 5
            ):
                assignments[id(c)] = "farm"

        # Spawn sparingly: keep a Cave force in place, retain food for meals,
        # and avoid delaying the finish when the Dragon is nearly defeated.
        cave_force = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if getattr(v, "location", None) == "Cave"
            and getattr(v, "hp", 0) > 0
            and getattr(v, "steps_since_meal", 0) < 5
        )
        candidates = [
            c for c in components
            if id(c) not in assignments
            and getattr(c, "steps_since_meal", 0) <= 2
        ]
        candidates.sort(
            key=lambda c: (
                getattr(c, "role", "") != "Warrior",
                getattr(c, "steps_since_meal", 0),
            )
        )

        meals_reserved = min(len(due), wheat)
        reserve = max(8, population)
        if (
            cave_force >= 1
            and dragon_hp > 20
            and wheat - meals_reserved >= 12 + reserve
            and len(candidates) >= 2
        ):
            for c in candidates[:2]:
                assignments[id(c)] = "spawn warrior"

        # Send healthy surplus villagers to reinforce the attack. Keep any
        # unassigned, hungry villagers in the Village rather than risk starvation.
        for c in components:
            if id(c) not in assignments:
                if getattr(c, "steps_since_meal", 0) >= 4:
                    assignments[id(c)] = "farm"
                else:
                    assignments[id(c)] = "cave"

        for c in components:
            environment.assign_group(c, assignments[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            # A Cave villager sent home at hunger 3 or 4 can travel to the
            # Village and eat before reaching six steps without a meal.
            if hp <= 2 or hunger >= self._return_threshold(c):
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```