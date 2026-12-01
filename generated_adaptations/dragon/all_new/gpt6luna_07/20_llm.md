The failures followed from sending Farmers into the Cave: that reduced food production and undermined the Warrior-spawning pipeline. This restores the strategy that passed all tests: Farmers stay in the Village except when spawning, fed Warriors attack, and Cave villagers return at hunger 3 so they can eat before the starvation deadline. I’d keep this version’s proven behavior rather than apply the unverified endgame change.```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._initial_farmers = None
        self._farmer_spawned = False
        self._attacks_this_visit = {}

    @staticmethod
    def _get(obj, name, default=0):
        return getattr(obj, name, default)

    @staticmethod
    def _key(v):
        name = getattr(v, "name", None)
        return ("name", name) if name is not None else ("id", id(v))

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

        # Feed the hungriest villagers first, before they approach starvation.
        hungry = sorted(
            (
                v for v in villagers
                if self._get(v, "steps_since_meal", 0) >= 3
            ),
            key=lambda v: self._get(v, "steps_since_meal", 0),
            reverse=True,
        )
        eaters = hungry[:wheat]
        eater_ids = {id(v) for v in eaters}
        for v in eaters:
            environment.assign_group(v, "eat")

        available = [v for v in villagers if id(v) not in eater_ids]
        wheat_left = wheat - len(eaters)

        # Spawn an extra Farmer once, then prioritize building a Warrior force.
        if not self._farmer_spawned:
            spawn_group, spawn_cost = "spawn farmer", 10
        else:
            spawn_group, spawn_cost = "spawn warrior", 12

        can_spawn = (
            len(available) >= 2
            and wheat_left >= spawn_cost + min(population, 4)
        )

        spawner_ids = set()
        if can_spawn:
            # Use Farmers to spawn when possible, keeping Warriors free to fight.
            candidates = sorted(
                available,
                key=lambda v: self._get(v, "role", "") != "Farmer",
            )
            for v in candidates[:2]:
                environment.assign_group(v, spawn_group)
                spawner_ids.add(id(v))
            if spawn_group == "spawn farmer":
                self._farmer_spawned = True

        for v in available:
            if id(v) in spawner_ids:
                continue

            if self._get(v, "role", "") == "Farmer":
                environment.assign_group(v, "farm")
            elif self._get(v, "steps_since_meal", 0) == 0:
                # Dispatch Warriors just after eating so their Cave trip
                # includes as many productive attacks as possible.
                self._attacks_this_visit[self._key(v)] = 0
                environment.assign_group(v, "cave")
            else:
                # Wait in the Village until fed before starting another trip.
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            key = self._key(v)
            hunger = self._get(v, "steps_since_meal", 0)
            attacks = self._attacks_this_visit.get(key, 0)

            # At hunger 3, return so the travel step gets the villager home
            # before the required hunger-4 return warning.
            if hunger >= 3:
                environment.assign_group(v, "village")
                self._attacks_this_visit.pop(key, None)
            else:
                environment.assign_group(v, "attack")
                self._attacks_this_visit[key] = attacks + 1
```