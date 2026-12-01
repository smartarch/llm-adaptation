The strategy should preserve a dependable food supply while building a Warrior attack force. It feeds villagers before they approach starvation, keeps at least one Farmer working, uses surplus Farmers and wheat to spawn Warriors, and sends available Warriors to attack. Cave villagers return early enough to travel home and eat, with staggered return thresholds to reduce attack downtime. Every villager is explicitly assigned on every call.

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
        population = len(environment.warriors) + len(environment.farmers)
        assignments = {}

        # Feed villagers while they still have a safe margin. Prioritize those
        # with the longest time since their last meal.
        due = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 3),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        for c in due[:wheat]:
            assignments[id(c)] = "eat"
        meals = min(len(due), wheat)

        available = [c for c in components if id(c) not in assignments]
        farmers = [c for c in available if getattr(c, "role", "") == "Farmer"]

        # Spawn Warriors from surplus Farmers when supplies allow. Keep one
        # Farmer working, and keep a food reserve for meals.
        reserve = max(3, (population + 5) // 6 + 2)
        wheat_for_spawning = max(0, wheat - meals - reserve)
        spawn_pairs = min(
            max(0, (len(farmers) - 1) // 2),
            wheat_for_spawning // 12,
        )

        # If there are no Warriors yet, prioritize the first Warrior spawn
        # once the cost is available, even if the reserve is not yet met.
        warrior_count = len(environment.warriors)
        if warrior_count == 0 and len(farmers) >= 2 and wheat - meals >= 12:
            spawn_pairs = max(spawn_pairs, 1)

        spawned = set()
        for c in farmers[: 2 * spawn_pairs]:
            assignments[id(c)] = "spawn warrior"
            spawned.add(id(c))

        # Keep at least one Farmer producing food, and use additional Farmers
        # for production when the food supply is low.
        remaining_farmers = [
            c for c in farmers if id(c) not in assignments
        ]
        if remaining_farmers:
            workers = 1
            if wheat < max(4, population // 3):
                workers = len(remaining_farmers)
            for c in remaining_farmers[:workers]:
                assignments[id(c)] = "farm"

        # Any villager too hungry to safely leave stays in the Village.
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

            # Return early enough to travel to the Village and eat before
            # starvation. Staggering helps preserve some ongoing attacks.
            if hunger >= self._return_threshold(c) or hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```