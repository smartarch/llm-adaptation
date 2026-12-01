The starvation failures came from sending hungry villagers to work or travel instead of explicitly assigning them to **eat**. This version prioritizes meals for villagers nearing the limit, keeps Farmers in the Village to replenish food, and sends Warriors to spawn or attack only after urgent meals and food production are accounted for. Cave fighters return at staggered hunger thresholds so they can reach the Village and eat before starvation.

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
        assignments = {}

        # Eat the most urgent villagers first. Villagers not yet due stay in
        # the Village if food is currently insufficient.
        due = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        for c in due[:wheat]:
            assignments[id(c)] = "eat"

        # Farmers who are not eating remain at work to keep food production
        # running. Other hungry villagers can also work while food is low.
        for c in components:
            if id(c) in assignments:
                continue
            if getattr(c, "role", "") == "Farmer":
                assignments[id(c)] = "farm"
            elif getattr(c, "steps_since_meal", 0) >= 4 and wheat < len(due):
                assignments[id(c)] = "farm"

        available_warriors = [
            c for c in components
            if id(c) not in assignments
            and getattr(c, "role", "") == "Warrior"
            and getattr(c, "steps_since_meal", 0) <= 2
        ]

        # Spend only genuine surplus on a Warrior spawn. A pair is required
        # for each spawned villager; keep a small meal reserve.
        meal_cost = min(len(due), wheat)
        reserve = max(2, population // 2)
        if wheat - meal_cost >= 12 + reserve and len(available_warriors) >= 2:
            for c in available_warriors[:2]:
                assignments[id(c)] = "spawn warrior"

        # Everyone else who is not farming, eating, or spawning heads to the
        # Cave. Explicitly assign every component on every call.
        for c in components:
            group = assignments.get(id(c), "cave")
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            # Leave early enough to travel to the Village and eat before
            # reaching six consecutive steps without a meal.
            if hp <= 1 or hunger >= self._return_threshold(c):
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```