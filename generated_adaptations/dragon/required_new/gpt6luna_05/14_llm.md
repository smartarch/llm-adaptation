The repeated failures suggest the strategy needs to convert early food into attack power rather than spend turns maintaining a large farming workforce or repeatedly retreating. This version keeps just one Farmer working when possible, feeds villagers as they become due, and uses surplus wheat to spawn Warriors in pairs. Cave fighters return in staggered cohorts at hunger 3 or 4, leaving time to reach the Village and eat; healthy villagers in the Village otherwise head to the Cave.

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
        dragon_hp = getattr(environment.dragon, "hp", 0)
        all_villagers = list(environment.warriors) + list(environment.farmers)
        assignments = {}

        # Eat at hunger 4 or later, prioritizing the most urgent villagers.
        due = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        for c in due[:wheat]:
            assignments[id(c)] = "eat"

        # Maintain one food producer where possible. If all Farmers are due
        # to eat, use another available villager to farm instead.
        available = [c for c in components if id(c) not in assignments]
        safe_farmers = [
            c for c in available
            if getattr(c, "role", "") == "Farmer"
            and getattr(c, "steps_since_meal", 0) <= 3
        ]
        if safe_farmers:
            assignments[id(safe_farmers[0])] = "farm"
        elif available and wheat == 0:
            worker = min(
                available,
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )
            assignments[id(worker)] = "farm"

        cave_force = sum(
            1 for v in all_villagers
            if getattr(v, "location", None) == "Cave"
            and getattr(v, "hp", 0) > 0
        )

        # Spawn Warriors from surplus wheat. If there is not yet an attacker
        # in the Cave, limit spawning to one pair so other healthy villagers
        # can establish an attack force.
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

        meals_spent = min(len(due), wheat)
        wheat_left = wheat - meals_spent
        if dragon_hp > 0 and wheat_left >= 12:
            pairs = min(len(candidates) // 2, wheat_left // 12)
            if cave_force == 0:
                pairs = min(pairs, 1)
            for c in candidates[:2 * pairs]:
                assignments[id(c)] = "spawn warrior"

        # Keep villagers who cannot safely travel in the Village. Send all
        # other unassigned villagers to join the attack.
        for c in components:
            if id(c) not in assignments:
                if getattr(c, "steps_since_meal", 0) >= 3:
                    assignments[id(c)] = "farm"
                else:
                    assignments[id(c)] = "cave"

        for c in components:
            environment.assign_group(c, assignments[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            if hunger >= self._return_threshold(c):
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```