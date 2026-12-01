The previous version could leave too few villagers available to form a spawn pair, and its late-game mode could stop producing Warriors entirely. This version prioritizes Warrior spawns whenever a pair and enough wheat are available, only farms when it cannot spawn, and keeps Cave villagers rotating back in time to eat. It also avoids stopping spawns just because the Dragon is low on HP.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.farmers) + len(environment.warriors)

        # Eat before hunger becomes critical. Cave villagers return early
        # enough to reach the Village and eat safely.
        eaters = [v for v in villagers if getattr(v, "steps_since_meal", 0) >= 4]
        for v in eaters:
            self._assign(environment, v, "eat")

        available = [v for v in villagers if v not in eaters]
        farmers = [v for v in available if getattr(v, "role", "") == "Farmer"]

        # Keep a meal reserve, but use a pair to spawn if doing so preserves
        # one meal per villager. When population is small, spawning takes
        # priority over farming so the force can grow quickly.
        reserve = max(1, population)
        can_afford_spawn = wheat >= 12 + reserve

        if len(available) < 2 or not can_afford_spawn:
            farm_worker = None
            if farmers:
                farm_worker = min(farmers, key=lambda v: getattr(v, "hp", 0))
            elif available:
                farm_worker = min(available, key=lambda v: getattr(v, "hp", 0))

            if farm_worker is not None:
                self._assign(environment, farm_worker, "farm")

            for v in available:
                if v is not farm_worker:
                    self._assign(environment, v, "cave")
            return

        # Spawn Warriors in pairs, retaining a Farmer to work only when
        # there are enough villagers to spare one.
        farm_worker = None
        if population >= 5 and farmers and len(available) >= 3:
            farm_worker = min(farmers, key=lambda v: getattr(v, "hp", 0))
            self._assign(environment, farm_worker, "farm")

        candidates = [v for v in available if v is not farm_worker]
        spawn_count = min(len(candidates) // 2, max(0, (wheat - reserve) // 12))
        spawner_count = spawn_count * 2

        for v in candidates[:spawner_count]:
            self._assign(environment, v, "spawn warrior")

        for v in candidates[spawner_count:]:
            self._assign(environment, v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = getattr(v, "steps_since_meal", 0)

            # Return with enough time to make the trip and eat before
            # reaching the starvation threshold.
            if hunger >= 3:
                self._assign(environment, v, "village")
            else:
                self._assign(environment, v, "attack")
```