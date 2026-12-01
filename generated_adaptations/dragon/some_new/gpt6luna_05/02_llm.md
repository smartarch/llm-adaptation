The strategy keeps enough villagers farming to maintain a food reserve, feeds villagers before they risk starvation, and uses surplus villagers and wheat to spawn warriors. It sends eligible villagers to attack as soon as possible; cave villagers return to the Village before hunger becomes dangerous. Every component is explicitly assigned on every call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, environment.farm.wheat)

        all_villagers = list(environment.warriors) + list(environment.farmers)
        population = max(1, len(all_villagers))
        dragon_hp = environment.dragon.hp

        # Avoid spending food and time on spawning when the villagers already
        # have enough potential damage to finish the Dragon soon.
        total_damage = sum(
            3 if str(v.role).lower() == "warrior" else 1
            for v in all_villagers
            if v.steps_since_meal < 6
        )
        stop_spawning = dragon_hp <= 2 * total_damage

        assignments = {}
        used = set()

        def put(villager, group):
            assignments[id(villager)] = group
            used.add(id(villager))

        # Feed the hungriest villagers first. Feeding at four missed steps
        # gives a buffer before the six-step starvation threshold.
        urgent = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meals_available = int(wheat)
        for villager in urgent:
            put(villager, "eat")
            if meals_available > 0:
                meals_available -= 1

        food_after_meals = max(0, wheat - (len(urgent) - meals_available))

        # When food is below one meal per villager, farm enough to rebuild
        # that reserve. Farmers are preferred; warriors can help if needed.
        if food_after_meals < population:
            deficit = population - food_after_meals
            available = [v for v in villagers if id(v) not in used]
            farmers = [v for v in available if str(v.role).lower() == "farmer"]
            warriors = [v for v in available if str(v.role).lower() == "warrior"]

            for villager in farmers:
                if deficit <= 0:
                    break
                put(villager, "farm")
                deficit -= 5

            for villager in warriors:
                if deficit <= 0:
                    break
                put(villager, "farm")
                deficit -= 2

        # Spawn warriors only from surplus wheat, preserving a food reserve.
        # Spawn groups are made from villagers who are not needed to eat or farm.
        reserve = min(population, max(2, population // 2))
        spendable_wheat = max(0, wheat - len(urgent) - reserve)
        warrior_pairs = spendable_wheat // 12

        eligible = [
            v for v in villagers
            if id(v) not in used and v.steps_since_meal <= 2
        ]

        if not stop_spawning and dragon_hp > 0:
            pairs_to_spawn = min(warrior_pairs, len(eligible) // 2)
            for villager in eligible[: 2 * pairs_to_spawn]:
                put(villager, "spawn warrior")

        # Keep villagers who are nearly due for a meal in the Village.
        # Everyone else heads to the Cave to contribute damage.
        for villager in villagers:
            if id(villager) in used:
                continue
            if villager.steps_since_meal >= 3:
                put(villager, "farm")
            else:
                put(villager, "cave")

        for villager in villagers:
            environment.assign_group(villager, assignments[id(villager)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Allow one step to travel back, then eat in the Village before
            # reaching the starvation threshold.
            if villager.steps_since_meal >= 4:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```