The remaining optional failures come from sending Cave warriors back too soon. I’ll keep them attacking until their meal clock reaches 4; given they are sent over recently fed, that leaves time for at least two attacks before the return trip. The rest of the strategy stays unchanged. **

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

        # Eat with a margin, especially for villagers returning from the Cave.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                put(villager, "eat")

        free = [v for v in villagers if id(v) not in assigned]

        # Grow the population early and make sure to add a Farmer.
        farmer_spawn_needed = (
            not self._spawned_farmer
            and population < 5
            and wheat >= 10 + population
        )
        if farmer_spawn_needed and len(free) >= 2:
            for villager in free[:2]:
                put(villager, "spawn farmer")
            self._spawned_farmer = True

        free = [v for v in villagers if id(v) not in assigned]

        # Replenish and expand the Warrior force while preserving a food reserve.
        dragon_hp = max(0, environment.dragon.hp)
        warrior_target = min(10, max(6, math.ceil(dragon_hp / 10)))
        reserve = population
        if (
            len(warriors) < warrior_target
            and wheat >= 12 + reserve
            and len(free) >= 2
        ):
            for villager in free[:2]:
                put(villager, "spawn warrior")

        free = [v for v in villagers if id(v) not in assigned]

        # Keep food production sufficient for meals; increase it when stores
        # are low.
        farm_goal = max(1, math.ceil(population / 6))
        if wheat < population + 12:
            farm_goal += 5

        farm_candidates = sorted(
            free,
            key=lambda v: (v.role != "Farmer", -v.hp)
        )
        farm_output = 0
        for villager in farm_candidates:
            if farm_output >= farm_goal:
                break
            put(villager, "farm")
            farm_output += 5 if villager.role == "Farmer" else 2

        # Send recently fed Warriors so they have time to attack twice before
        # needing to return for food.
        free = [v for v in villagers if id(v) not in assigned]
        for villager in sorted(free, key=lambda v: (-v.hp, v.steps_since_meal)):
            if villager.role == "Warrior" and villager.steps_since_meal <= 1:
                put(villager, "cave")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        dragon_hp = max(0, environment.dragon.hp)

        possible_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.hp > 0 and v.steps_since_meal < 6
        )
        can_finish = possible_damage >= dragon_hp

        assigned = set()

        def put(villager, group):
            self._assign(environment, villager, group)
            assigned.add(id(villager))

        for villager in villagers:
            if villager.role != "Warrior":
                put(villager, "village")
                continue

            # A villager sent over recently fed can attack on multiple turns
            # before reaching this threshold. Retreat at 4 to allow time to
            # travel back and eat before starvation.
            needs_food_soon = villager.steps_since_meal >= 4
            dangerously_weak = villager.hp <= 1

            if (needs_food_soon or dangerously_weak) and not can_finish:
                put(villager, "village")
            else:
                put(villager, "attack")

        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "village")
```