The reports suggest the strategy needs a steady Warrior-spawning pipeline without sending Farmers to the Cave. This version keeps Farmers in the Village except when they form a spawn pair, spawns a Farmer until one has been added, then prioritizes Warriors. It spends wheat only when there is enough for the spawn cost and a meal reserve, feeds villagers near the starvation limit, and keeps Cave Warriors attacking until they need food or are critically weak. I can’t run the test harness here, so this is a revised strategy rather than a claim that it passes every seed.```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._initial_farmers = None
        self._farmer_spawned = False

    @staticmethod
    def _get(obj, name, default=0):
        return getattr(obj, name, default)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(getattr(environment, "farmers", []))
        warriors = list(getattr(environment, "warriors", []))

        if self._initial_farmers is None:
            self._initial_farmers = len(farmers)
        if len(farmers) > self._initial_farmers:
            self._farmer_spawned = True

        population = len(farmers) + len(warriors)
        wheat = max(0, int(self._get(environment.farm, "wheat", 0)))

        # Eat when close to the starvation threshold. If wheat is limited,
        # serve the villagers who have gone longest without a meal first.
        hungry = sorted(
            (v for v in villagers
             if self._get(v, "steps_since_meal", 0) >= 4),
            key=lambda v: self._get(v, "steps_since_meal", 0),
            reverse=True,
        )
        eaters = hungry[:wheat]
        eater_ids = {id(v) for v in eaters}
        for v in eaters:
            environment.assign_group(v, "eat")

        available = [v for v in villagers if id(v) not in eater_ids]
        wheat_after_meals = wheat - len(eaters)

        # Secure at least one additional Farmer, then use the spawn capacity
        # to build the Warrior force.
        if not self._farmer_spawned:
            spawn_group, spawn_cost = "spawn farmer", 10
        else:
            spawn_group, spawn_cost = "spawn warrior", 12

        # Keep enough wheat for one meal per villager, but do not require an
        # oversized reserve that prevents recruiting a fighting force.
        can_spawn = (
            len(available) >= 2
            and wheat_after_meals >= spawn_cost + min(population, 4)
        )

        spawner_ids = set()
        if can_spawn:
            # Prefer using Farmers as spawners, leaving Warriors free to fight.
            candidates = sorted(
                available,
                key=lambda v: self._get(v, "role", "") != "Farmer",
            )
            for v in candidates[:2]:
                environment.assign_group(v, spawn_group)
                spawner_ids.add(id(v))

        # Farmers not recruited for spawning remain in the Village and work.
        # Warriors should leave for the Cave as soon as they are available.
        for v in available:
            if id(v) in spawner_ids:
                continue
            if self._get(v, "role", "") == "Farmer":
                environment.assign_group(v, "farm")
            else:
                environment.assign_group(v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = self._get(v, "steps_since_meal", 0)
            hp = self._get(v, "hp", 0)

            # Return early enough to travel to the Village before starvation.
            # A Warrior otherwise stays and attacks, avoiding unnecessary
            # breaks in damage that let the Dragon regenerate.
            if hunger >= 5 or hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```