The main failure mode is spending villagers and wheat on spawning while leaving too little capacity to sustain food or attacks. This version first assigns meals to villagers approaching the starvation limit, keeps a small Farmer workforce, and only then spends surplus wheat on Warrior spawns. Villagers in the Cave return in staggered cohorts early enough to travel home and eat safely; everyone else is explicitly assigned to attack or another Village action.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._cohorts = {}

    def _return_at(self, component):
        # Stagger trips to the Village, reducing the chance that the entire
        # Cave force stops attacking on the same turn.
        key = id(component)
        if key not in self._cohorts:
            self._cohorts[key] = len(self._cohorts) % 2
        return 3 if self._cohorts[key] == 0 else 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        population = len(environment.warriors) + len(environment.farmers)
        dragon_hp = getattr(environment.dragon, "hp", 0)
        assignments = {}

        # At four steps without a meal, eat now if possible. If food is
        # unavailable, work in the Village rather than risk a starvation
        # violation by travelling or spawning.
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

        # Keep enough Farmers at work to support the population, while
        # preferring a small workforce so the rest can fight.
        available = [c for c in components if id(c) not in assignments]
        available_farmers = [
            c for c in available if getattr(c, "role", "") == "Farmer"
        ]
        target_workers = min(
            len(available_farmers),
            max(1, (population + 24) // 25),
        )

        # In a food shortage, put all available Farmers to work.
        if wheat < max(2, population // 3):
            target_workers = len(available_farmers)

        workers = sorted(
            available_farmers,
            key=lambda c: getattr(c, "steps_since_meal", 0),
        )[:target_workers]
        for c in workers:
            assignments[id(c)] = "farm"

        # At hunger 3, do not send a villager away from the Village. They can
        # farm for one more turn and eat at hunger 4.
        for c in available:
            if (
                id(c) not in assignments
                and getattr(c, "steps_since_meal", 0) >= 3
            ):
                assignments[id(c)] = "farm"

        # Spend only wheat left after urgent meals and a modest food reserve.
        # Assign villagers in pairs for each Warrior spawn.
        remaining = [c for c in components if id(c) not in assignments]
        candidates = [
            c for c in remaining
            if getattr(c, "steps_since_meal", 0) <= 2
        ]
        candidates.sort(
            key=lambda c: (
                getattr(c, "role", "") != "Warrior",
                getattr(c, "steps_since_meal", 0),
            )
        )

        meals = min(len(due), wheat)
        reserve = max(2, population // 3)
        spawn_budget = max(0, (wheat - meals - reserve) // 12)
        if dragon_hp > 0 and spawn_budget:
            spawn_pairs = min(len(candidates) // 2, spawn_budget)
            for c in candidates[:2 * spawn_pairs]:
                assignments[id(c)] = "spawn warrior"

        # Keep any remaining hungry villagers in the Village; send the
        # healthy surplus to join the fight.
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
            hp = getattr(c, "hp", 0)

            # Returning at hunger 3 or 4 leaves time to travel and eat in the
            # Village before the villager reaches six steps without a meal.
            if hp <= 1 or hunger >= self._return_at(c):
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```