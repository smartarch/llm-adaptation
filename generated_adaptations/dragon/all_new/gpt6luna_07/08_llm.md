The previous version could leave too few villagers farming or send Cave villagers back before they had attacked enough. This version keeps Farmers in the Village except when they are needed as a spawn pair, spawns a Farmer at least once and then prioritizes Warriors, and sends fed Warriors to attack. Cave Warriors generally get several attacks before returning to eat; villagers near starvation are fed first when they reach the Village.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._initial_farmer_count = None

    @staticmethod
    def _get(obj, attr, default=0):
        return getattr(obj, attr, default)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(getattr(environment, "farmers", []))
        warriors = list(getattr(environment, "warriors", []))

        if self._initial_farmer_count is None:
            self._initial_farmer_count = len(farmers)

        population = len(farmers) + len(warriors)
        wheat = max(0, int(self._get(environment.farm, "wheat", 0)))

        # Feed villagers before they reach the starvation limit.
        hungry = sorted(
            (v for v in villagers
             if self._get(v, "steps_since_meal", 0) >= 3),
            key=lambda v: self._get(v, "steps_since_meal", 0),
            reverse=True,
        )
        eaters = hungry[:wheat]
        eaten_ids = {id(v) for v in eaters}
        for v in eaters:
            environment.assign_group(v, "eat")

        available = [v for v in villagers if id(v) not in eaten_ids]
        wheat_left = wheat - len(eaters)

        # Spawn a Farmer at least once; after that, build the Warrior force.
        has_new_farmer = len(farmers) > self._initial_farmer_count
        if not has_new_farmer:
            spawn_group, cost = "spawn farmer", 10
        else:
            spawn_group, cost = "spawn warrior", 12

        # Preserve a one-meal-per-villager reserve before spawning.
        can_spawn = (
            len(available) >= 2
            and wheat_left >= cost + population
        )

        spawner_ids = set()
        if can_spawn:
            # Use Farmers for spawning first, keeping Warriors available to fight.
            candidates = sorted(
                available,
                key=lambda v: self._get(v, "role", "") != "Farmer",
            )
            for v in candidates[:2]:
                environment.assign_group(v, spawn_group)
                spawner_ids.add(id(v))

        dragon_hp = max(0, self._get(environment.dragon, "hp", 100))
        cave_count = sum(
            1 for v in farmers + warriors
            if self._get(v, "location", "") == "Cave"
        )

        for v in available:
            if id(v) in spawner_ids:
                continue

            if self._get(v, "role", "") == "Farmer":
                # Farmers remain food producers unless the Cave has no force
                # or the Dragon is nearly defeated.
                if dragon_hp <= 20 or cave_count == 0:
                    environment.assign_group(v, "cave")
                else:
                    environment.assign_group(v, "farm")
            else:
                environment.assign_group(v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = self._get(v, "steps_since_meal", 0)
            hp = self._get(v, "hp", 0)

            # Return in time to reach the Village and eat before starvation.
            # Waiting until hunger 4 usually allows multiple attacks after
            # traveling to the Cave, while avoiding needless early retreats.
            if hunger >= 4 or hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```