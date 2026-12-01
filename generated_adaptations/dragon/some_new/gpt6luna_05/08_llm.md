The policy should build its first warrior force reliably, then keep pressure on the Dragon rather than reserving too many villagers or too much wheat. This version farms with the whole Village while no Warriors exist and wheat is insufficient to spawn; once spawning is affordable, it assigns villagers in pairs and keeps only a small food-production crew. Villagers eat when due, and cave villagers return before starvation becomes a risk.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _is_warrior(v):
        return str(v.role).lower().startswith("warrior")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))
        dragon_hp = environment.dragon.hp

        assignments = {}
        used = set()

        def put(v, group):
            assignments[id(v)] = group
            used.add(id(v))

        warriors_alive = sum(1 for v in all_villagers if self._is_warrior(v))

        # Feed villagers before assigning wheat to anything else.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 3),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meal_count = min(wheat, len(hungry))
        for v in hungry[:meal_count]:
            put(v, "eat")
        wheat_left = wheat - meal_count

        available = [v for v in villagers if id(v) not in used]

        # Establish the first warrior pair as soon as the Village can afford it.
        # Until then, keep villagers working in the Village to build the stock.
        if warriors_alive == 0:
            if wheat_left >= 12 and len(available) >= 2:
                for v in available[:2]:
                    put(v, "spawn warrior")
            else:
                for v in available:
                    put(v, "farm")

        else:
            # Keep a small farming crew so food remains sustainable, scaling up
            # only for a very large population or dangerously low food stocks.
            population = max(1, len(all_villagers))
            farm_count = max(1, (population + 24) // 25)
            if wheat_left < 6:
                farm_count = max(farm_count, min(2, len(available)))

            farmers = [v for v in available if not self._is_warrior(v)]
            workers = farmers + [v for v in available if self._is_warrior(v)]
            for v in workers[:farm_count]:
                put(v, "farm")

            # When the Dragon is nearly defeated, use available villagers to
            # attack instead of spending turns on more spawns.
            if dragon_hp > 12:
                available = [v for v in villagers if id(v) not in used]
                # Keep wheat for meals likely to be needed next turn.
                meal_reserve = sum(
                    1 for v in all_villagers
                    if v.steps_since_meal >= 3
                )
                spendable = max(0, wheat_left - meal_reserve)
                pairs = min(spendable // 12, len(available) // 2)
                for v in available[: 2 * pairs]:
                    put(v, "spawn warrior")

        # Everyone not eating, farming, or spawning heads to the Cave.
        for v in villagers:
            if id(v) not in used:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            if v.steps_since_meal >= 3:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```