The current policy leaves Cave damage on the table by sending every Farmer back to farm. I’d keep the food-production target, but when wheat stores are healthy, send surplus, recently fed villagers—including Farmers—to help attack. In the Cave, they attack while fed and able, then turn back at three steps without a meal so they can reach the Village in time to eat. This aims to increase damage without sacrificing the food and travel safeguards that passed the required tests.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._spawned_farmer = False

    @staticmethod
    def _population(environment):
        return len(environment.warriors) + len(environment.farmers)

    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = environment.farm.wheat
        population = self._population(environment)
        warriors = list(environment.warriors)
        assigned = set()

        def put(villager, group):
            self._assign(environment, villager, group)
            assigned.add(id(villager))

        for villager in villagers:
            if villager.steps_since_meal >= 4:
                put(villager, "eat")

        free = [v for v in villagers if id(v) not in assigned]

        # Establish a Farmer early, provided there is a meal reserve after
        # paying the spawn cost.
        if (
            not self._spawned_farmer
            and population < 5
            and wheat >= 10 + population
            and len(free) >= 2
        ):
            for villager in free[:2]:
                put(villager, "spawn farmer")
            self._spawned_farmer = True

        free = [v for v in villagers if id(v) not in assigned]

        # Build a substantial Warrior force, but leave wheat for meals.
        dragon_hp = max(0, environment.dragon.hp)
        warrior_target = min(12, max(8, math.ceil(dragon_hp / 8)))
        if (
            len(warriors) < warrior_target
            and wheat >= 12 + population
            and len(free) >= 2
        ):
            for villager in free[:2]:
                put(villager, "spawn warrior")

        free = [v for v in villagers if id(v) not in assigned]

        # Provide enough farm output for expected meals; increase production
        # when reserves are low.
        farm_goal = max(1, math.ceil(population / 6))
        if wheat < population + 12:
            farm_goal += 5

        farm_output = 0
        for villager in sorted(free, key=lambda v: (v.role != "Farmer", -v.hp)):
            if farm_output >= farm_goal:
                break
            put(villager, "farm")
            farm_output += 5 if villager.role == "Farmer" else 2

        free = [v for v in villagers if id(v) not in assigned]

        # Warriors are the primary attackers. When wheat is plentiful, use
        # surplus fed villagers as additional damage rather than idle farm
        # labour.
        surplus_food = wheat >= population + 12
        candidates = sorted(
            free,
            key=lambda v: (
                v.role != "Warrior",
                -v.hp,
                v.steps_since_meal,
            ),
        )
        for villager in candidates:
            if villager.steps_since_meal != 0 or villager.hp <= 1:
                continue
            if villager.role == "Warrior" or surplus_food:
                put(villager, "cave")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        assigned = set()

        def put(villager, group):
            self._assign(environment, villager, group)
            assigned.add(id(villager))

        for villager in villagers:
            # Begin the return trip early enough to arrive in the Village
            # before the starvation threshold.
            if villager.steps_since_meal >= 3 or villager.hp <= 1:
                put(villager, "village")
            else:
                put(villager, "attack")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "village")
```