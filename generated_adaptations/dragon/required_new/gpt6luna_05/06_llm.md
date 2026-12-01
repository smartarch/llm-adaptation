The key changes are to build a Warrior force early and keep attacks staggered. The strategy reserves at least one villager to farm, spends surplus wheat on Warrior spawns, and sends other available villagers to attack. Cave fighters return at staggered hunger thresholds so they can eat in the Village before starving, while reducing the chance that the entire force stops attacking together.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _return_threshold(self, component):
        # Stable per-instance split into two cohorts to stagger trips home.
        if not hasattr(self, "_cohorts"):
            self._cohorts = {}
        key = id(component)
        if key not in self._cohorts:
            self._cohorts[key] = len(self._cohorts) % 2
        return 3 if self._cohorts[key] == 0 else 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.warriors) + len(environment.farmers)

        # Eat the most urgent villagers first whenever food is available.
        due = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        eating = set()
        for c in due[:int(wheat)]:
            eating.add(id(c))

        assignments = {id(c): "eat" for c in eating}
        available = [c for c in components if id(c) not in assignments]

        # Keep a Farmer working whenever possible. If there are no Farmers,
        # use a Warrior as a temporary food producer when supplies are low.
        farmers = [c for c in available if getattr(c, "role", "") == "Farmer"]
        worker = None
        if farmers:
            worker = min(farmers, key=lambda c: getattr(c, "steps_since_meal", 0))
        elif available and wheat < max(4, population):
            worker = min(available, key=lambda c: getattr(c, "steps_since_meal", 0))

        if worker is not None:
            assignments[id(worker)] = "farm"
            available.remove(worker)

        # Use pairs of surplus villagers to spawn Warriors, but retain a small
        # wheat reserve for meals and future food production.
        reserve = max(2, population // 2)
        spawn_count = 0
        if wheat >= 12 + reserve:
            candidates = [
                c for c in available
                if getattr(c, "steps_since_meal", 0) <= 2
            ]
            candidates.sort(
                key=lambda c: (
                    getattr(c, "role", "") != "Warrior",
                    getattr(c, "steps_since_meal", 0),
                )
            )
            spawn_count = (len(candidates) // 2) * 2
            for c in candidates[:spawn_count]:
                assignments[id(c)] = "spawn warrior"
                available.remove(c)

        # Hungry villagers remain in the Village to work until they can eat;
        # everyone else joins the attack force.
        for c in available:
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

            if hp <= 1 or hunger >= self._return_threshold(c):
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```