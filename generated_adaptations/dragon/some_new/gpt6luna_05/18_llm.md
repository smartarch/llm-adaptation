The earlier policies could leave too few villagers in the Village to farm or form a spawn pair, starving the economy of both wheat and Warriors. This version prioritizes meals and a small food reserve, keeps one Farmer working when possible, and uses surplus wheat to spawn Warrior pairs. It sends surplus villagers to attack, while returning Cave villagers when they are due to eat or when the Village needs people to sustain farming and spawning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _is_warrior(v):
        return str(v.role).lower().startswith("warrior")

    @staticmethod
    def _is_farmer(v):
        return str(v.role).lower().startswith("farmer")

    @staticmethod
    def _location(v):
        return str(getattr(v, "location", "")).lower()

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))

        assignments = {}
        assigned = set()

        def put(v, group):
            assignments[id(v)] = group
            assigned.add(id(v))

        population = max(1, len(everyone))
        warriors = sum(1 for v in everyone if self._is_warrior(v))

        # Feed villagers before using wheat to spawn. Leave a reserve for
        # villagers who will need a meal very soon, including those in the Cave.
        due_here = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        due_count = sum(1 for v in everyone if v.steps_since_meal >= 4)
        meal_count = min(wheat, len(due_here))
        for v in due_here[:meal_count]:
            put(v, "eat")

        wheat_after_meals = wheat - meal_count
        meal_reserve = sum(
            1 for v in everyone
            if v.steps_since_meal == 3
        )

        available = [
            v for v in villagers
            if id(v) not in assigned and v.hp > 0
        ]

        # Keep food production going when there is not enough wheat for
        # current and imminent meals. Prefer a Farmer.
        food_floor = max(4, min(population, 8))
        need_farming = (
            wheat_after_meals < food_floor + meal_reserve
            or (wheat_after_meals < 12 and due_count > meal_count)
        )
        if need_farming and available:
            farmer_candidates = [v for v in available if self._is_farmer(v)]
            worker = farmer_candidates[0] if farmer_candidates else available[0]
            put(worker, "farm")

        available = [
            v for v in villagers
            if id(v) not in assigned and v.hp > 0
        ]

        # Maintain Warrior production whenever wheat permits. Keep only a
        # small meal reserve; the farm worker replenishes wheat.
        spendable = max(0, wheat_after_meals - meal_reserve)
        pairs = min(spendable // 12, len(available) // 2)

        # When no Warriors exist, prioritize the first affordable pair.
        if warriors == 0 and wheat_after_meals >= 12:
            pairs = max(pairs, min(1, len(available) // 2))

        for v in available[: 2 * pairs]:
            put(v, "spawn warrior")

        # If stores are low and no one was selected to farm above, assign a
        # worker now rather than letting the food supply collapse.
        remaining = [
            v for v in villagers
            if id(v) not in assigned and v.hp > 0
        ]
        if wheat_after_meals < 4 and remaining:
            farmer_candidates = [v for v in remaining if self._is_farmer(v)]
            put(farmer_candidates[0] if farmer_candidates else remaining[0], "farm")

        # Everyone else heads to the Cave, where available villagers attack.
        for v in villagers:
            if id(v) not in assigned:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))

        village_count = sum(1 for v in everyone if self._location(v) == "village")
        village_farmers = sum(
            1 for v in environment.farmers
            if self._location(v) == "village"
        )

        # Try to keep a farming worker and, when there is enough wheat,
        # a pair of villagers available for spawning.
        target = 1
        if wheat >= 12:
            target = 3
        elif village_farmers == 0:
            target = 1

        return_slots = max(0, target - village_count)
        ordered = sorted(
            villagers,
            key=lambda v: (
                0 if v.steps_since_meal >= 4 else 1,
                -v.steps_since_meal,
                0 if self._is_farmer(v) else 1,
                v.hp,
            ),
        )

        for v in ordered:
            # Return early enough to travel home and eat before starvation.
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
                if return_slots:
                    return_slots -= 1
            elif return_slots:
                environment.assign_group(v, "village")
                return_slots -= 1
            else:
                environment.assign_group(v, "attack")
```