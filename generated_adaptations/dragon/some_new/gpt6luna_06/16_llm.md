The earlier policy could reserve a Farmer before choosing a spawn pair, leaving too few villagers to recruit—especially when there were no Warriors to begin with. This version selects a spawn pair first, prioritizes feeding and keeps a Farmer farming when the food supply is low. It recruits toward a larger Warrior force when wheat can cover both the spawn and near-term meals; otherwise, villagers go to farm or Cave. Cave villagers return at hunger 3, giving them time to reach the Village and eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        warrior_count = len(warriors)

        # Feed the hungriest villagers first, without making an unaffordable
        # meal assignment.
        available = []
        remaining_wheat = wheat
        eaters = set()

        for villager in sorted(
            components,
            key=lambda v: v.steps_since_meal,
            reverse=True,
        ):
            if villager.steps_since_meal >= 4 and remaining_wheat >= 1:
                environment.assign_group(villager, "eat")
                eaters.add(villager)
                remaining_wheat -= 1
            else:
                available.append(villager)

        # Preserve food for villagers who are close to needing a meal, while
        # still allowing recruitment to start as soon as resources permit.
        all_villagers = warriors + farmers
        due_soon = sum(
            1 for v in all_villagers
            if v.steps_since_meal >= 3 and v not in eaters
        )
        meal_reserve = max(1, due_soon)

        # Recruit a substantial fighting force. Select the pair before
        # reserving farmers, so low Warrior counts cannot stall recruitment.
        target_warriors = 8
        candidates = sorted(
            available,
            key=lambda v: (v.steps_since_meal, v.role != "Farmer"),
        )
        spawn_pair = []
        if (
            dragon_hp > 0
            and warrior_count < target_warriors
            and len(candidates) >= 2
            and remaining_wheat >= 12 + meal_reserve
        ):
            spawn_pair = candidates[:2]
            for villager in spawn_pair:
                environment.assign_group(villager, "spawn warrior")

        spawned = set(spawn_pair)
        remaining = [v for v in available if v not in spawned]
        farmers_here = [v for v in remaining if v.role == "Farmer"]

        # Keep food production going if the reserve is low. While no Warriors
        # exist, leave the remaining non-spawning villagers in the Village to
        # farm until the first Warrior has been recruited.
        farming = set()
        if dragon_hp > 0 and warrior_count == 0:
            farming.update(remaining)
        elif dragon_hp > 0 and remaining_wheat < 12 and farmers_here:
            farming.add(min(farmers_here, key=lambda v: v.steps_since_meal))

        for villager in remaining:
            if villager in farming:
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return before hunger reaches 4, so the villager can travel home
            # and eat without crossing the starvation deadline.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```