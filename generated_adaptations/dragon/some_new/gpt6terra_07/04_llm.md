The main correction is to **always send Cave villagers back at four steps without food**, even when an immediate kill looks possible. To improve speed, the strategy also sends surplus farmers to fight and can spawn multiple warriors in a step when food and villagers permit.

The strategy remains heuristic: Dragon attacks and insufficient food can prevent a win or make the feeding requirement impossible to satisfy.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.farmers) + list(environment.warriors)
        wheat = environment.farm.wheat
        assignments = {}

        # Feed those closest to starvation first. Feed warriors at three
        # steps so they can make a useful trip to the Cave afterward.
        hungry = sorted(
            (
                v for v in villagers
                if v.steps_since_meal >= 4
                or (v.role == "Warrior" and v.steps_since_meal >= 3)
            ),
            key=lambda v: (v.steps_since_meal, -v.hp),
            reverse=True,
        )
        for v in hungry:
            if wheat >= 1:
                assignments[id(v)] = "eat"
                wheat -= 1

        available = [v for v in villagers if id(v) not in assignments]

        # Keep one efficient producer in the Village when possible.
        producer = None
        if available:
            producer = max(
                available,
                key=lambda v: (
                    v.role == "Farmer",
                    -v.steps_since_meal,
                    v.hp,
                ),
            )
            assignments[id(producer)] = "farm"

        # If only one villager remains, farming indefinitely cannot win.
        if (
            len(everyone) == 1
            and producer is not None
            and producer.steps_since_meal <= 2
        ):
            assignments[id(producer)] = "cave"

        # Reserve food for future meals, including villagers returning
        # from the Cave. Spawn multiple warriors if resources allow.
        food_reserve = max(4, len(everyone) + 2)
        warrior_count = len(environment.warriors)
        candidates = [v for v in available if v is not producer]

        # Farmers make good spawn parents: this leaves warriors free to
        # travel to the Cave.
        candidates.sort(
            key=lambda v: (
                v.role != "Farmer",
                v.steps_since_meal,
                -v.hp,
            )
        )

        while (
            step < 18
            and environment.dragon.hp > 18
            and warrior_count < 8
            and len(candidates) >= 2
            and wheat >= 12 + food_reserve
        ):
            first = candidates.pop(0)
            second = candidates.pop(0)
            assignments[id(first)] = "spawn warrior"
            assignments[id(second)] = "spawn warrior"
            wheat -= 12
            warrior_count += 1
            food_reserve += 1

        # Send fed warriors immediately. Surplus farmers join the attack
        # when enough food remains; otherwise they build the food reserve.
        for v in villagers:
            if id(v) in assignments:
                continue

            if v.steps_since_meal <= 2 and (
                v.role == "Warrior" or wheat >= food_reserve + 6
            ):
                assignments[id(v)] = "cave"
            else:
                assignments[id(v)] = "farm"

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            # Do not make an exception for a potential killing blow:
            # returning now leaves a step to travel and a step to eat.
            if v.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```