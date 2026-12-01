The earlier strategies either spent too many turns on food and spawning or let the Cave attack force disappear while villagers made synchronized trips. This version keeps at least one Farmer working, eats before villagers reach the starvation limit, and builds toward a modest Warrior force only when there is enough wheat. As the Dragon gets low, it stops spawning and sends healthy villagers to fight. Cave fighters return at staggered hunger thresholds, with low-health villagers withdrawn for safety.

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
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))
        warriors = list(environment.warriors)
        assignments = {}

        # Eat before approaching six consecutive steps without a meal.
        hungry = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        for c in hungry[:wheat]:
            assignments[id(c)] = "eat"
        meals = min(wheat, len(hungry))

        remaining = [c for c in components if id(c) not in assignments]
        farmers = [c for c in remaining if getattr(c, "role", "") == "Farmer"]

        # Keep a food producer in the Village. If no Farmer is available and
        # there is no wheat, use a non-critical villager to restart production.
        worker = None
        if farmers:
            worker = min(
                farmers,
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )
        elif wheat == 0 and remaining:
            worker = min(
                remaining,
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )
        if worker is not None:
            assignments[id(worker)] = "farm"

        remaining = [c for c in components if id(c) not in assignments]
        warrior_count = sum(1 for w in warriors if getattr(w, "hp", 0) > 0)

        # Build a small Warrior force early, but stop spawning near the end
        # so available villagers can contribute damage immediately.
        if dragon_hp > 25 and warrior_count < 4:
            eligible = [
                c for c in remaining
                if getattr(c, "steps_since_meal", 0) <= 2
            ]
            eligible.sort(
                key=lambda c: (
                    getattr(c, "role", "") != "Farmer",
                    getattr(c, "steps_since_meal", 0),
                )
            )

            # One pair creates one Warrior. Retain the farm worker selected
            # above and avoid spending wheat needed for urgent meals.
            wheat_left = max(0, wheat - meals)
            if len(eligible) >= 2 and wheat_left >= 12:
                for c in eligible[:2]:
                    assignments[id(c)] = "spawn warrior"

        for c in components:
            if id(c) not in assignments:
                # Do not send a nearly due villager away from the Village.
                if getattr(c, "steps_since_meal", 0) >= 5:
                    assignments[id(c)] = "farm"
                else:
                    assignments[id(c)] = "cave"

        for c in components:
            environment.assign_group(c, assignments[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            # Return early enough to travel home and eat before starvation;
            # stagger thresholds so some villagers can keep attacking.
            if hp <= 2 or hunger >= self._return_threshold(c):
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```