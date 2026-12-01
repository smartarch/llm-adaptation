The previous version could spend wheat on meals and then still assign a pair to spawn, leaving too little wheat for the spawn action. This version budgets for meals first and assigns at most one Warrior-spawn pair per turn. It also keeps food production going, sends available villagers to attack, and sends Cave villagers home at hunger 3 so they can reach the Village and eat before starving.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        eaters = []
        available = []
        for villager in components:
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "eat")
                eaters.append(villager)
            else:
                available.append(villager)

        # Only recruit if the wheat remaining after meals can pay the full
        # Warrior cost. Leave a small buffer so meal assignments cannot
        # accidentally make the spawn unaffordable.
        warriors = len(environment.warriors)
        farmers = len(environment.farmers)
        population = warriors + farmers
        wheat_after_meals = wheat - len(eaters)
        reserve = max(2, (population + 5) // 6)

        recruits = []
        if (
            dragon_hp > 0
            and len(available) >= 2
            and wheat_after_meals >= 12 + reserve
        ):
            # Choose the least hungry villagers for the spawn group.
            candidates = sorted(
                available,
                key=lambda v: v.steps_since_meal
            )
            recruits = candidates[:2]
            for villager in recruits:
                environment.assign_group(villager, "spawn warrior")

        recruited = set(recruits)
        remaining = [v for v in available if v not in recruited]

        # Keep a Farmer working when the food reserve is low. Two Farmers
        # provide a stronger buffer for a large population.
        farmers_here = [v for v in remaining if v.role == "Farmer"]
        farmers_to_keep = 0
        if dragon_hp > 0:
            if wheat < 15:
                farmers_to_keep = min(2, len(farmers_here))
            elif wheat < 35:
                farmers_to_keep = min(1, len(farmers_here))

        farmers_here.sort(key=lambda v: v.steps_since_meal)
        working = set(farmers_here[:farmers_to_keep])

        for villager in remaining:
            if villager in working:
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Leaving at hunger 3 allows one step of travel and time to eat
            # after arrival in the Village, before the starvation deadline.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```