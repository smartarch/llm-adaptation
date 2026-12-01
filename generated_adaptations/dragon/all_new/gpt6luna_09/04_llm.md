The main change is to keep farmers in the Village instead of cycling them through the Cave, while using pairs of farmers to spawn warriors when wheat allows. Warriors attack in the Cave and return when hungry or critically injured, leaving time to travel home and eat. This aims to sustain attacks without starving the population.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _value(component, name, default=0):
        try:
            return float(getattr(component, name, default) or 0)
        except (TypeError, ValueError):
            return float(default)

    @staticmethod
    def _is_farmer(component):
        return str(getattr(component, "role", "")).lower() == "farmer"

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        assign = environment.assign_group
        wheat = max(0, int(self._value(environment.farm, "wheat")))
        warriors = list(getattr(environment, "warriors", []))
        farmers = list(getattr(environment, "farmers", []))
        village_farmers = [v for v in villagers if self._is_farmer(v)]
        total_population = len(warriors) + len(farmers)
        assigned = set()

        # Feed villagers before they reach the starvation threshold. Prioritize
        # those who have gone longest without a meal.
        hungry = sorted(
            (v for v in villagers if self._value(v, "steps_since_meal") >= 4),
            key=lambda v: (
                -self._value(v, "steps_since_meal"),
                self._value(v, "hp"),
            ),
        )
        fed = hungry[:wheat]
        for villager in fed:
            assign(villager, "eat")
            assigned.add(id(villager))
        wheat -= len(fed)

        free_farmers = [v for v in village_farmers if id(v) not in assigned]
        warrior_count = len(warriors)

        # Save a farmer to work when possible. If there are only two farmers,
        # allow both to spawn when the population needs warriors.
        if len(free_farmers) >= 3:
            spawnable_farmers = free_farmers[:-1]
        elif len(free_farmers) == 2 and warrior_count >= 2 and total_population >= 5:
            spawnable_farmers = []
        else:
            spawnable_farmers = free_farmers[:]

        # Spawn warriors early, especially when there are none. Each pair must
        # be assigned to the spawn group in the same step.
        spawn_role = None
        if warrior_count < 2:
            spawn_role = "spawn warrior"
        elif total_population < 5 and len(farmers) < 3:
            spawn_role = "spawn farmer"
        elif warrior_count < 8:
            spawn_role = "spawn warrior"

        spawn_cost = 10 if spawn_role == "spawn farmer" else 12
        pair_count = min(len(spawnable_farmers) // 2, wheat // spawn_cost) if spawn_role else 0

        for villager in spawnable_farmers[: 2 * pair_count]:
            assign(villager, spawn_role)
            assigned.add(id(villager))
        wheat -= pair_count * spawn_cost

        # Farmers not eating or spawning stay to produce wheat. Village
        # warriors head to the Cave unless they need a meal first.
        for villager in villagers:
            if id(villager) in assigned:
                continue
            if self._is_farmer(villager):
                assign(villager, "farm")
            else:
                assign(villager, "cave")
            assigned.add(id(villager))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = self._value(villager, "steps_since_meal")
            hp = self._value(villager, "hp")

            if not str(getattr(villager, "role", "")).lower() == "warrior":
                environment.assign_group(villager, "village")
            elif hunger >= 4 or hp <= 1:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```