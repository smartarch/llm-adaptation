The failures indicate that villagers must leave the Cave before their hunger reaches 4: at hunger 3, they need to start the one-step trip back so they can eat in the Village. The updated strategy prioritizes feeding, recruits Warriors whenever there is enough wheat for the cost and a small meal reserve, and sends healthy villagers to attack while retaining some farming capacity when food is low.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        warrior_count = len(environment.warriors)
        population = len(environment.warriors) + len(environment.farmers)

        available = []
        for villager in components:
            # Eating at this threshold leaves room for travel and avoids
            # reaching six consecutive steps without a meal.
            if villager.steps_since_meal >= 4:
                environment.assign_group(villager, "eat")
            else:
                available.append(villager)

        # Use two villagers to recruit a Warrior when the food cost and at
        # least a small meal reserve are available. Prioritize this when no
        # Warriors exist so an attacking force can get started promptly.
        meal_reserve = max(1, (population + 5) // 6)
        if (
            dragon_hp > 0
            and warrior_count < 10
            and wheat >= 12 + meal_reserve
        ):
            ready = [
                v for v in available
                if v.steps_since_meal <= 2
            ]
            if len(ready) >= 2:
                recruits = ready[:2]
                for villager in recruits:
                    environment.assign_group(villager, "spawn warrior")
                available = [v for v in available if v not in recruits]

        # Preserve a farmer for food production when the wheat reserve is
        # low. Otherwise, send available villagers to help finish the fight.
        farmers = [v for v in available if v.role == "Farmer"]
        keep_farmer = None
        if farmers and dragon_hp > 0 and wheat < 20:
            keep_farmer = min(farmers, key=lambda v: v.steps_since_meal)

        for villager in available:
            if villager is keep_farmer:
                environment.assign_group(villager, "farm")
            elif villager.steps_since_meal <= 2:
                environment.assign_group(villager, "cave")
            else:
                environment.assign_group(villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Start the trip home at hunger 3. Waiting until hunger 4 leaves
            # the villager in the Cave for the step the tests flag.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```