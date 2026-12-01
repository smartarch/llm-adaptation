I’m changing the priority order: keep food production steady, eat before villagers approach starvation, and turn surplus wheat into Warriors rather than repeatedly sending villagers into long farming or spawn cycles. Cave fighters return with enough margin to eat and travel back; when possible, stagger their returns so attacks continue while some villagers are away. This cannot guarantee a win without knowing the initial roster and exact turn-resolution order, but it directly addresses the food and attack interruptions in the reports.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._cohorts = {}

    def _threshold(self, component):
        key = id(component)
        if key not in self._cohorts:
            self._cohorts[key] = len(self._cohorts) % 2
        return 3 if self._cohorts[key] == 0 else 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        population = len(environment.warriors) + len(environment.farmers)
        dragon_hp = getattr(environment.dragon, "hp", 0)
        assignments = {}

        # Feed those who need a meal soon. At hunger 3, eating now leaves
        # ample margin for the next trip to the Cave.
        hungry = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 3),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        meals = min(wheat, len(hungry))
        for c in hungry[:meals]:
            assignments[id(c)] = "eat"

        # Keep one villager working, preferably a Farmer. This provides a
        # reliable food supply without holding most of the force in the Village.
        remaining = [c for c in components if id(c) not in assignments]
        safe_farmers = [
            c for c in remaining
            if getattr(c, "role", "") == "Farmer"
        ]
        if safe_farmers:
            worker = min(
                safe_farmers,
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )
            assignments[id(worker)] = "farm"
        elif remaining and wheat == 0:
            worker = min(
                remaining,
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )
            assignments[id(worker)] = "farm"

        cave_attackers = sum(
            1 for c in list(environment.warriors) + list(environment.farmers)
            if getattr(c, "location", None) == "Cave"
            and getattr(c, "hp", 0) > 0
            and getattr(c, "steps_since_meal", 0) < 5
        )

        # Spawn at most one Warrior per turn from surplus wheat. Prefer using
        # Farmers for the pair, preserving existing Warriors for combat.
        eligible = [
            c for c in components
            if id(c) not in assignments
            and getattr(c, "steps_since_meal", 0) <= 2
        ]
        eligible.sort(
            key=lambda c: (
                getattr(c, "role", "") != "Farmer",
                getattr(c, "steps_since_meal", 0),
            )
        )

        wheat_after_meals = wheat - meals
        reserve = max(2, population // 4)
        if (
            dragon_hp > 0
            and wheat_after_meals >= 12 + reserve
            and len(eligible) >= 2
            and (cave_attackers > 0 or step <= 1)
        ):
            for c in eligible[:2]:
                assignments[id(c)] = "spawn warrior"

        # Keep any dangerously hungry villagers in the Village. The rest
        # reinforce the Cave; every component is assigned explicitly below.
        for c in components:
            if id(c) not in assignments:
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

            # Return early enough to travel to the Village and eat safely.
            # A low-health villager is withdrawn rather than left to die in
            # the Cave.
            if hunger >= self._threshold(c) or hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```