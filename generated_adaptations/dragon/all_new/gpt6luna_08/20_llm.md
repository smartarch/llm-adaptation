I’ll revert dispatch to Warriors with `steps_since_meal == 0`. That avoids sending them before they’re fully fed, giving them a better chance to complete their Cave attack stint while keeping Farmers in the Village and preserving the safe return threshold. I’ll also explicitly assign every component on each call. **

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

        # Eat promptly to keep villagers safe while working or travelling.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                put(villager, "eat")

        free = [v for v in villagers if id(v) not in assigned]

        # Spawn a Farmer early when the population is small and a meal reserve
        # remains after the spawn cost.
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

        # Build a strong Warrior force while preserving food for meals.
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

        # Maintain food production, increasing it when wheat stores are low.
        farm_goal = max(1, math.ceil(population / 6))
        if wheat < population + 12:
            farm_goal += 5

        farm_output = 0
        farm_candidates = sorted(
            (v for v in free if v.role == "Farmer"),
            key=lambda v: -v.hp,
        )
        farm_candidates += sorted(
            (v for v in free if v.role != "Farmer"),
            key=lambda v: -v.hp,
        )

        for villager in farm_candidates:
            if farm_output >= farm_goal:
                break
            put(villager, "farm")
            farm_output += 5 if villager.role == "Farmer" else 2

        # Send only fully fed Warriors, giving them the longest possible
        # attack window before they need to return for food.
        free = [v for v in villagers if id(v) not in assigned]
        for villager in sorted(free, key=lambda v: -v.hp):
            if (
                villager.role == "Warrior"
                and villager.hp > 1
                and villager.steps_since_meal == 0
            ):
                put(villager, "cave")

        # Farmers remain in the Village; assign every remaining villager.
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
                # Start the return trip before the villager reaches the
                # starvation threshold; travel to the Village takes a step.
                put(villager, "village")
            else:
                put(villager, "attack")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "village")
```