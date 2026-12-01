The strategy keeps a village worker producing food, breeds warriors when wheat reserves allow, and sends fed warriors on short raids. Cave villagers return in time to eat before reaching six steps without food. Farmers join raids only when there is spare food and another worker remains.

The meal requirement can only be met when the initial state and available wheat make it feasible; if food is insufficient, the strategy prioritizes the hungriest villagers and farms to recover.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.farmers) + list(environment.warriors)
        wheat = max(0, int(environment.farm.wheat))
        assignments = {}

        # Feed villagers who must eat this step. If food is insufficient,
        # prioritize those who have gone longest without a meal.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 5),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for v in hungry:
            if wheat > 0:
                assignments[id(v)] = "eat"
                wheat -= 1
            else:
                assignments[id(v)] = "farm"

        available = [v for v in villagers if id(v) not in assignments]

        # Normally keep a villager farming, preferably a farmer. A lone
        # survivor must still be allowed to attempt the dragon.
        keeper = None
        if available and len(all_villagers) > 1:
            keeper = min(
                available,
                key=lambda v: (v.role != "Farmer", -v.steps_since_meal),
            )

        # Spawn at most one villager per step, using only existing wheat and
        # retaining one meal per current villager plus one for the newborn.
        reserve = len(all_villagers) + 1
        spawn_group = None
        cost = 0
        if step < 12 and not environment.farmers and environment.dragon.hp > 40:
            spawn_group, cost = "spawn farmer", 10
        elif (
            step < 20
            and len(environment.warriors) < 7
            and environment.dragon.hp > 15
        ):
            spawn_group, cost = "spawn warrior", 12

        candidates = [v for v in available if v is not keeper]
        # With only two available villagers, temporarily use the worker too
        # if there is enough food buffered to afford a spawn.
        if (
            spawn_group
            and len(candidates) < 2
            and len(available) == 2
            and wheat >= cost + reserve + 4
        ):
            candidates = list(available)
            keeper = None

        if spawn_group and len(candidates) >= 2 and wheat >= cost + reserve:
            # Prefer using warriors or villagers not yet ready for a raid,
            # preserving farmers' higher farm production where possible.
            candidates.sort(
                key=lambda v: (v.role == "Farmer", v.steps_since_meal <= 2)
            )
            for v in candidates[:2]:
                assignments[id(v)] = spawn_group

        if keeper is not None and id(keeper) not in assignments:
            assignments[id(keeper)] = "farm"

        for v in available:
            if id(v) in assignments:
                continue

            ready = v.steps_since_meal <= 2
            if v.role == "Warrior" and ready:
                assignments[id(v)] = "cave"
            elif (
                v.role == "Farmer"
                and ready
                and keeper is not None
                and wheat >= len(all_villagers) + 10
            ):
                assignments[id(v)] = "cave"
            elif len(all_villagers) == 1 and ready and wheat >= 1:
                assignments[id(v)] = "cave"
            else:
                assignments[id(v)] = "farm"

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)

        # Villagers at meal age 4 can safely attack only if the current
        # cave force can finish the dragon immediately.
        possible_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.steps_since_meal <= 4
        )
        finishing_attack = environment.dragon.hp <= possible_damage

        for v in villagers:
            if v.steps_since_meal <= 3:
                group = "attack"
            elif v.steps_since_meal == 4 and finishing_attack:
                group = "attack"
            else:
                group = "village"
            environment.assign_group(v, group)
```