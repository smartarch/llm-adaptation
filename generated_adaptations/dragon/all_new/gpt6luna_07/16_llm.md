The remaining optional failures are consistent with Warriors being sent on a new Cave trip just as the Dragon is nearly defeated, or retreating at low HP before getting two attacks in. This revision avoids dispatching another Warrior when the Dragon is almost dead and a Cave force is already present. It also tracks attacks during each Cave visit, so low HP alone won’t interrupt the first two attacks; the hunger-based return timing remains in place to satisfy the required food constraint. I can’t verify the test suite here.```py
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

        # Feed the most hungry villagers first, with a margin for the return
        # trip from the Cave.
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

        if not self._farmer_spawned:
            spawn_group, spawn_cost = "spawn farmer", 10
        else:
            spawn_group, spawn_cost = "spawn warrior", 12

        # Retain a small food reserve while permitting early recruitment.
        can_spawn = (
            len(available) >= 2
            and wheat_left >= spawn_cost + min(population, 4)
        )

        spawner_ids = set()
        if can_spawn:
            # Recruit using Farmers first, keeping Warriors available for the
            # Cave.
            candidates = sorted(
                available,
                key=lambda v: self._get(v, "role", "") != "Farmer",
            )
            for v in candidates[:2]:
                environment.assign_group(v, spawn_group)
                spawner_ids.add(id(v))
            if spawn_group == "spawn farmer":
                self._farmer_spawned = True

        dragon_hp = max(0, self._get(environment.dragon, "hp", 100))
        cave_residents = [
            v for v in farmers + warriors
            if self._get(v, "location", "") == "Cave"
        ]
        cave_has_force = bool(cave_residents)

        for v in available:
            if id(v) in spawner_ids:
                continue

            if self._get(v, "role", "") == "Farmer":
                environment.assign_group(v, "farm")
                continue

            hunger = self._get(v, "steps_since_meal", 0)
            if hunger == 0 and not (dragon_hp <= 6 and cave_has_force):
                self._attacks_this_visit[self._key(v)] = 0
                environment.assign_group(v, "cave")
            else:
                # Keep Warriors in the Village until fed, or hold them back
                # if the existing Cave force is about to finish the Dragon.
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            key = self._key(v)
            hunger = self._get(v, "steps_since_meal", 0)
            hp = self._get(v, "hp", 0)
            attacks = self._attacks_this_visit.get(key, 0)

            # Leaving at hunger 3 allows the travel step back to the Village
            # before the starvation warning threshold.
            if hunger >= 3 or (hp <= 1 and attacks >= 2):
                environment.assign_group(v, "village")
                self._attacks_this_visit.pop(key, None)
            else:
                environment.assign_group(v, "attack")
                self._attacks_this_visit[key] = attacks + 1
```