The safest improvement is to avoid making Warriors wait an extra Village turn after eating. I’ll send eligible Warriors when their meal counter is 0 or 1, while keeping Farmers in the Village and retaining the tested Cave return threshold. That can bring attacks forward without changing the food and travel safeguards. The larger force and spawning policy remain unchanged.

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

        # Eat promptly so villagers can safely work or travel.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                put(villager, "eat")

        free = [v for v in villagers if id(v) not in assigned]

        # Spawn a Farmer early when the population is small and food stores
        # can cover both the spawn cost and a meal reserve.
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

        # Build a substantial Warrior force while maintaining a food reserve.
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

        # Keep enough workers farming, with extra production when stores are low.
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

        free = [v for v in villagers if id(v) not in assigned]

        # Dispatch Warriors as soon as they are fed, without making them wait
        # for an exact zero meal counter.
        for villager in sorted(
            free,
            key=lambda v: (v.steps_since_meal, -v.hp),
        ):
            if (
                villager.role == "Warrior"
                and villager.hp > 1
                and villager.steps_since_meal <= 1
            ):
                put(villager, "cave")

        # Farmers stay in the Village; assign all remaining components.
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
                # Start returning before reaching the starvation threshold;
                # travel to the Village takes one step.
                put(villager, "village")
            else:
                put(villager, "attack")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "village")
```