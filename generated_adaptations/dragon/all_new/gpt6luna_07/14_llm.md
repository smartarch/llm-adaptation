The required-test failures come from leaving Cave villagers there until hunger reaches 4: the report says they must start moving at 4, so the strategy should send them back at 3. To give Warriors time to attack before their next food trip, this version sends only freshly fed Warriors to the Cave and keeps Farmers in the Village. It continues feeding the hungriest villagers first and spawning Warriors after securing an additional Farmer. I can’t run the test harness here, but this directly addresses the reported starvation timing.```py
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

        # Feed villagers with the greatest hunger first.
        hungry = sorted(
            (v for v in villagers
             if self._get(v, "steps_since_meal", 0) >= 3),
            key=lambda v: self._get(v, "steps_since_meal", 0),
            reverse=True,
        )
        eaters = hungry[:wheat]
        eater_ids = {id(v) for v in eaters}
        for v in eaters:
            environment.assign_group(v, "eat")

        available = [v for v in villagers if id(v) not in eater_ids]
        wheat_left = wheat - len(eaters)

        # Add a Farmer first, then use available pairs to produce Warriors.
        if not self._farmer_spawned:
            spawn_group, spawn_cost = "spawn farmer", 10
        else:
            spawn_group, spawn_cost = "spawn warrior", 12

        # Keep a modest meal reserve while still allowing recruitment.
        can_spawn = (
            len(available) >= 2
            and wheat_left >= spawn_cost + min(population, 4)
        )

        spawner_ids = set()
        if can_spawn:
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
                # Start Cave trips just after eating so Warriors can attack
                # before they need to travel back for another meal.
                environment.assign_group(v, "cave")
            else:
                # Stay in the Village until fed; do not start a Cave trip
                # with hunger already accumulated.
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = self._get(v, "steps_since_meal", 0)
            hp = self._get(v, "hp", 0)

            # Leave at hunger 3 so the travel step returns the villager to
            # the Village before the required return-at-hunger-4 point.
            if hunger >= 3 or hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```