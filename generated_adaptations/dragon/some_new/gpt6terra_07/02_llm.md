The strategy keeps a food producer in the Village when possible, uses surplus wheat to spawn warriors, and sends fed villagers to attack. Cave villagers normally return when their meal counter reaches 4, leaving time to travel and eat before six steps pass. If the current Cave group can kill the Dragon immediately, it attacks instead.

This is a heuristic: limited wheat, an unfavorable initial state, or Dragon attacks can make it impossible to guarantee either regular meals or victory.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.farmers) + list(environment.warriors)
        wheat = environment.farm.wheat
        assignments = {}

        # Spend only wheat already available, prioritizing the hungriest.
        hungry = sorted(
            (
                v for v in villagers
                if v.steps_since_meal >= 4
                or (v.role == "Warrior" and v.steps_since_meal >= 3)
            ),
            key=lambda v: v.steps_since_meal,
            reverse=True,
        )
        for v in hungry:
            if wheat >= 1:
                assignments[id(v)] = "eat"
                wheat -= 1

        available = [v for v in villagers if id(v) not in assignments]

        # Keep a producer behind, especially when food reserves are low.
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

        # Build an army while leaving a small food reserve. A pair produces
        # one warrior; one spawning pair per step limits economic disruption.
        warrior_count = len(environment.warriors)
        food_reserve = min(4, len(all_villagers))
        can_spawn = (
            step < 20
            and environment.dragon.hp > 12
            and warrior_count < 7
            and wheat >= 12 + food_reserve
        )
        if can_spawn:
            candidates = [v for v in available if v is not producer]
            # With only two available villagers, temporarily use the producer
            # as the second parent if the current food reserve permits it.
            if len(candidates) < 2 and len(available) == 2:
                candidates = list(available)

            if len(candidates) >= 2:
                candidates.sort(
                    key=lambda v: (
                        v.role == "Farmer",
                        v.steps_since_meal,
                        -v.hp,
                    )
                )
                for v in candidates[:2]:
                    assignments[id(v)] = "spawn warrior"
                wheat -= 12

        # Send fed warriors, and surplus farmers, to fight. Villagers who
        # cannot safely make the trip stay and produce food.
        food_target = 12 + 3 * len(all_villagers)
        for v in villagers:
            if id(v) in assignments:
                continue
            if (
                v.steps_since_meal <= 2
                and (v.role == "Warrior" or wheat >= food_target)
            ):
                assignments[id(v)] = "cave"
            else:
                assignments[id(v)] = "farm"

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        available_damage = sum(
            (3 if v.role == "Warrior" else 1)
            for v in villagers
            if v.steps_since_meal < 5
        )
        can_finish = available_damage >= environment.dragon.hp

        for v in villagers:
            if v.steps_since_meal < 5 and (
                can_finish or v.steps_since_meal < 4
            ):
                group = "attack"
            else:
                group = "village"
            environment.assign_group(v, group)
```