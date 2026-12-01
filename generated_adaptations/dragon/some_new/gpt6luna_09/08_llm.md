The prior policy could spend nearly every turn spawning, leaving too few villagers attacking to overcome the Dragon’s regeneration and retaliation. This version caps spawning at one Warrior per turn and targets a limited fighting force, then directs spare villagers to attack. It also delays Cave returns until villagers need the trip to eat, while still leaving time to avoid starvation.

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
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))
        population = len(environment.farmers) + len(environment.warriors)
        warrior_count = len(environment.warriors)

        # Feed before hunger reaches six consecutive steps without a meal.
        eaters = [
            v for v in villagers
            if getattr(v, "steps_since_meal", 0) >= 5
        ]
        for v in eaters:
            self._assign(environment, v, "eat")

        available = [v for v in villagers if v not in eaters]
        if not available:
            return

        # When the Dragon is nearly defeated, prioritize getting everyone
        # able to fight into the Cave rather than farming or spawning.
        if dragon_hp <= 12:
            for v in available:
                self._assign(environment, v, "cave")
            return

        farmers = [v for v in available if getattr(v, "role", "") == "Farmer"]
        reserve = max(1, population)
        can_spawn = (
            warrior_count < 7
            and wheat >= 12 + reserve
            and len(available) >= 2
        )

        # With a small population, grow the fighting force before assigning
        # a villager to farm. Later, keep one Farmer working when possible.
        farm_worker = None
        if population >= 5 and farmers:
            farm_worker = min(farmers, key=lambda v: getattr(v, "hp", 0))
            self._assign(environment, farm_worker, "farm")

        candidates = [v for v in available if v is not farm_worker]

        # Spawn no more than one pair per step. This builds Warriors early
        # without keeping the entire village occupied with spawning.
        if can_spawn and len(candidates) >= 2:
            spawn_pair = candidates[:2]
            for v in spawn_pair:
                self._assign(environment, v, "spawn warrior")
            candidates = candidates[2:]

        for v in candidates:
            self._assign(environment, v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = getattr(v, "steps_since_meal", 0)
            hp = getattr(v, "hp", 0)

            # A villager at hunger 4 can travel to the Village and eat on
            # the following step, before starving.
            if hunger >= 4 or hp <= 1:
                self._assign(environment, v, "village")
            else:
                self._assign(environment, v, "attack")
```