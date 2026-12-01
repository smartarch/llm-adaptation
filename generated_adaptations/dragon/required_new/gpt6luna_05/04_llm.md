The earlier strategy kept too many villagers farming, while its meal and return rules caused attack downtime—allowing the Dragon to regenerate. This version sends available villagers to the Cave, uses only a small food reserve and a minimal farming workforce, and staggers Cave return thresholds so the whole attack force is less likely to leave at once. Villagers return by hunger 3 or 4, leaving time to travel home and eat before starvation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._return_threshold = {}

    def _threshold(self, component):
        key = id(component)
        if key not in self._return_threshold:
            # Two staggered cohorts help avoid a synchronized break in attacks.
            self._return_threshold[key] = (
                3 if len(self._return_threshold) % 2 == 0 else 4
            )
        return self._return_threshold[key]

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.warriors) + len(environment.farmers)
        reserve_target = max(4, 2 * population)

        assignments = {}
        due = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )

        # Use available wheat for the most urgent meals first. If there is no
        # wheat, keep hungry villagers farming so food can be produced.
        meals = min(len(due), int(wheat))
        for c in due[:meals]:
            assignments[id(c)] = "eat"
        for c in due[meals:]:
            assignments[id(c)] = "farm"

        remaining = [c for c in components if id(c) not in assignments]

        # Maintain a small reserve when supplies are low, using a Farmer where
        # possible. All other available villagers head to the Cave.
        if wheat < reserve_target and remaining:
            farmers = [c for c in remaining if getattr(c, "role", "") == "Farmer"]
            worker = farmers[0] if farmers else remaining[0]
            assignments[id(worker)] = "farm"

        for c in components:
            if id(c) not in assignments:
                assignments[id(c)] = "cave"
            environment.assign_group(c, assignments[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            if hunger >= self._threshold(c) or hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```