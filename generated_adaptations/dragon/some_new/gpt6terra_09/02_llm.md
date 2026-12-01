Keep villagers fed before their sixth consecutive step without a meal. Warriors make short Cave trips, returning when their meal counter reaches 4 so they can eat on the following step. In the Village, produce wheat and spawn villagers when affordable, prioritizing a Farmer if none exists and otherwise building a small Warrior force. Every villager is explicitly assigned on every call.

This is a heuristic: feeding cannot be guaranteed from arbitrary starting states if there is insufficient wheat or a villager is already too far from food. Random Dragon attacks also prevent a guaranteed win.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assignments = {}

        # Feed the most urgent villagers first. Feed warriors early when
        # possible so their next Cave trip can include multiple attacks.
        urgent = sorted(
            (v for v in villagers if v.steps_since_meal >= 5),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in urgent:
            if wheat >= 1:
                assignments[id(villager)] = "eat"
                wheat -= 1

        for villager in villagers:
            if (
                id(villager) not in assignments
                and villager.role == "Warrior"
                and villager.steps_since_meal >= 2
                and wheat >= 1
            ):
                assignments[id(villager)] = "eat"
                wheat -= 1

        available = [v for v in villagers if id(v) not in assignments]

        # Reserve food for villagers who will soon need a meal, including
        # Cave villagers expected to return to the Village.
        reserve = sum(
            1
            for v in available
            if v.steps_since_meal >= 4
        )
        reserve += sum(
            1
            for v in farmers + warriors
            if v.location == "Cave" and v.steps_since_meal >= 3
        )

        # Use a pair to spawn when there is enough food after reservations.
        # Prefer keeping one villager free to farm when the population permits.
        spawn_group = None
        spawn_cost = 0
        if len(available) >= 2 and dragon_hp > 0:
            if not farmers:
                spawn_group, spawn_cost = "spawn farmer", 10
            elif (
                len(farmers) == 1
                and 2 <= len(warriors) < 4
                and dragon_hp > 70
            ):
                spawn_group, spawn_cost = "spawn farmer", 10
            elif (
                len(warriors) < 5
                and (not warriors or dragon_hp > 6 * len(warriors))
            ):
                spawn_group, spawn_cost = "spawn warrior", 12

        if spawn_group and wheat - reserve >= spawn_cost:
            # Retain a farmer as the farm worker if there are enough villagers.
            farm_keeper = None
            if len(available) >= 3:
                farm_keeper = max(
                    available,
                    key=lambda v: (v.role == "Farmer", -v.steps_since_meal),
                )
            candidates = [v for v in available if v is not farm_keeper]
            candidates.sort(
                key=lambda v: (v.role != "Farmer", -v.steps_since_meal)
            )
            for villager in candidates[:2]:
                assignments[id(villager)] = spawn_group

        remaining = [v for v in villagers if id(v) not in assignments]

        # Keep a worker in the Village if nobody else is available to farm.
        keeper = None
        if remaining:
            keeper = max(
                remaining,
                key=lambda v: (v.role == "Farmer", -v.steps_since_meal),
            )

        for villager in remaining:
            if (
                villager.role == "Warrior"
                and villager.steps_since_meal <= 1
                and (villager is not keeper or len(remaining) == 1 and farmers)
            ):
                assignments[id(villager)] = "cave"
            else:
                assignments[id(villager)] = "farm"

        for villager in villagers:
            environment.assign_group(villager, assignments[id(villager)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```