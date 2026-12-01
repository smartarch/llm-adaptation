The strategy keeps farmers producing food, uses available pairs to spawn warriors, and sends fed warriors to attack. Cave villagers return when their meal counter reaches 4, leaving time to travel and eat before reaching 6. Wheat is reserved for meals before spawning.

The feeding requirement cannot be guaranteed from every possible state—for example, if there is insufficient wheat or a villager is already too hungry to return in time. The strategy prioritizes feeding the hungriest villagers in those cases.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        wheat = max(0, int(environment.farm.wheat))

        # Default to farming; every assignment is explicitly issued below.
        assignments = ["farm"] * len(villagers)

        # Feed the most urgent villagers first. Warriors eat a little earlier
        # so they can complete a useful cave trip before their next meal.
        meal_candidates = sorted(
            range(len(villagers)),
            key=lambda i: villagers[i].steps_since_meal,
            reverse=True,
        )
        for i in meal_candidates:
            villager = villagers[i]
            threshold = 3 if villager.role == "Warrior" else 5
            if villager.steps_since_meal >= threshold and wheat > 0:
                assignments[i] = "eat"
                wheat -= 1

        # Retain a food buffer for both villagers here and returning fighters.
        # Spawn early enough for the new villager to contribute to the hunt.
        available = [
            i for i, v in enumerate(villagers)
            if assignments[i] == "farm" and v.steps_since_meal <= 3
        ]
        available.sort(
            key=lambda i: (
                villagers[i].role != "Warrior",
                villagers[i].steps_since_meal,
            )
        )

        spawn_group = None
        spawn_cost = 0
        if step < 22 and len(available) >= 2:
            if not farmers:
                spawn_group, spawn_cost = "spawn farmer", 10
            elif len(warriors) < 8:
                spawn_group, spawn_cost = "spawn warrior", 12

        if spawn_group and wheat >= spawn_cost + population + 4:
            for i in available[:2]:
                assignments[i] = spawn_group
            wheat -= spawn_cost

        # Keep food production in the village. Extra farmers can help fight.
        village_farmers = [
            i for i, v in enumerate(villagers)
            if v.role == "Farmer" and assignments[i] == "farm"
        ]
        farmers_to_keep = set(village_farmers[:2])

        # If there are no farmers, keep one warrior farming when possible.
        village_warriors = [
            i for i, v in enumerate(villagers)
            if v.role == "Warrior" and assignments[i] == "farm"
        ]
        warrior_to_keep = None
        if not farmers and len(village_warriors) >= 2:
            warrior_to_keep = village_warriors[-1]

        for i, villager in enumerate(villagers):
            if assignments[i] != "farm" or villager.steps_since_meal > 2:
                continue
            if villager.role == "Warrior" and i != warrior_to_keep:
                assignments[i] = "cave"
            elif villager.role == "Farmer" and i not in farmers_to_keep:
                assignments[i] = "cave"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```