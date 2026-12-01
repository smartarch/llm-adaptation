The key fix is to treat wheat as a turn-by-turn budget: assign meals only when wheat is actually available, and spawn only if the remaining wheat covers both the spawn cost and a reserve for future meals. The policy also keeps Farmers working when food is low, prioritizes an early Warrior spawn, and sends Cave villagers home early enough to eat on time. This avoids invalid assignments while maintaining food production and attack pressure.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        population = len(environment.warriors) + len(environment.farmers)
        warrior_count = len(environment.warriors)

        remaining_wheat = wheat
        available = []

        # Feed the hungriest villagers first, but never issue an unaffordable
        # meal assignment. Villagers without food remain available to farm.
        for villager in sorted(
            components,
            key=lambda v: v.steps_since_meal,
            reverse=True,
        ):
            if villager.steps_since_meal >= 4 and remaining_wheat >= 1:
                environment.assign_group(villager, "eat")
                remaining_wheat -= 1
            else:
                available.append(villager)

        # Spawn at most one Warrior each turn. Keep a meal-sized reserve per
        # villager so recruitment does not consume wheat needed imminently.
        spawn_pair = []
        if dragon_hp > 0 and len(available) >= 2:
            reserve = population
            candidates = sorted(
                available,
                key=lambda v: v.steps_since_meal,
            )
            if remaining_wheat >= 12 + reserve:
                spawn_pair = candidates[:2]
                for villager in spawn_pair:
                    environment.assign_group(villager, "spawn warrior")
                remaining_wheat -= 12
                spawned = set(spawn_pair)
                available = [v for v in available if v not in spawned]

        # Maintain production where possible. One Farmer produces enough to
        # support a moderate population; use two when the wheat reserve is
        # particularly low. With a small population, prioritize recruitment.
        farmers_here = [v for v in available if v.role == "Farmer"]
        farmers_here.sort(key=lambda v: v.steps_since_meal)

        farmers_to_keep = 0
        if dragon_hp > 0:
            if remaining_wheat < 12:
                farmers_to_keep = min(2, len(farmers_here))
            elif remaining_wheat < 24:
                farmers_to_keep = min(1, len(farmers_here))

        # If there are no Warriors yet, keep at least one Farmer farming when
        # possible, while the rest of the villagers prepare the first spawn.
        if warrior_count == 0 and farmers_here:
            farmers_to_keep = max(farmers_to_keep, 1)

        farming = set(farmers_here[:farmers_to_keep])
        for villager in available:
            if villager in farming:
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat

        for villager in components:
            # At hunger 3, moving now allows the villager to arrive in the
            # Village in time to eat before the starvation deadline.
            # Farmers return sooner when food is low so they can resume work.
            if (
                villager.steps_since_meal >= 3
                or (villager.role == "Farmer" and wheat < 12)
            ):
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```