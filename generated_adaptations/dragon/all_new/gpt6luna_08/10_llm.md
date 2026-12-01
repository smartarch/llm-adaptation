The previous policy already wins reliably, so I’d make a conservative change rather than alter the food and travel timing that passed the tests: build a somewhat larger Warrior force to increase damage and absorb losses. The rest of the strategy, including the Cave retreat threshold, stays the same.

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

        # Eat promptly so villagers can safely spend time travelling and fighting.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                put(villager, "eat")

        free = [v for v in villagers if id(v) not in assigned]

        # Add a Farmer early when the population is small and the food reserve
        # can cover both the spawn cost and meals.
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

        # Aim for a larger force than before to improve damage and resilience
        # to the Dragon's attacks.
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

        # Maintain food production, stepping it up when the wheat reserve is low.
        farm_goal = max(1, math.ceil(population / 6))
        if wheat < population + 12:
            farm_goal += 5

        farm_output = 0
        for villager in sorted(free, key=lambda v: (v.role != "Farmer", -v.hp)):
            if farm_output >= farm_goal:
                break
            put(villager, "farm")
            farm_output += 5 if villager.role == "Farmer" else 2

        # Dispatch recently fed, healthy Warriors. Sending them fresh gives
        # enough time to attack before they need to return for food.
        free = [v for v in villagers if id(v) not in assigned]
        for villager in sorted(free, key=lambda v: (-v.hp, v.steps_since_meal)):
            if (
                villager.role == "Warrior"
                and villager.hp >= 3
                and villager.steps_since_meal == 0
            ):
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
            if villager.role != "Warrior":
                put(villager, "village")
            elif villager.steps_since_meal >= 3:
                # Begin the return trip before reaching the starvation limit.
                put(villager, "village")
            else:
                put(villager, "attack")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "village")
```