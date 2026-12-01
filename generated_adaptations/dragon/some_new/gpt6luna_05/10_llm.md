The previous versions either held too much wheat back from spawning or stopped investing in combat before the Dragon was dead. This policy feeds villagers when due, keeps a small food reserve, spawns warriors whenever the reserve permits, and sends otherwise available villagers to attack. When the population is small, it can spawn farmers from surplus wheat to improve food production; cave villagers return early enough to eat safely.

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

        assignments = {}
        assigned = set()

        def put(v, group):
            assignments[id(v)] = group
            assigned.add(id(v))

        population = len(all_villagers)
        warriors_alive = sum(1 for v in all_villagers if self._is_warrior(v))

        # Feed villagers who need a meal soon, never assigning meals that
        # cannot be paid for from the current wheat supply.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 3),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meal_count = min(wheat, len(hungry))
        for v in hungry[:meal_count]:
            put(v, "eat")
        wheat_left = wheat - meal_count

        candidates = [
            v for v in villagers
            if id(v) not in assigned and v.steps_since_meal < 5
        ]

        # Keep one villager farming when stocks are low; a Farmer is preferred
        # because they produce more wheat.
        food_reserve = min(population, 5)
        needs_food = wheat_left < food_reserve + 5
        if needs_food and candidates:
            farmers = [v for v in candidates if not self._is_warrior(v)]
            worker = farmers[0] if farmers else candidates[0]
            put(worker, "farm")
            candidates = [v for v in candidates if id(v) not in assigned]

        # Spend wheat above a modest meal reserve on warriors. Keep this
        # enabled even when the Dragon is badly wounded: the fight is not over
        # until the Dragon is dead.
        spawn_reserve = min(population, 5)
        spendable = max(0, wheat_left - spawn_reserve)
        warrior_pairs = min(spendable // 12, len(candidates) // 2)

        # If there are no Warriors yet, prioritize getting the first pair
        # into production as soon as wheat and villagers permit it.
        if warriors_alive == 0 and wheat_left >= 12:
            warrior_pairs = max(warrior_pairs, min(1, len(candidates) // 2))

        for v in candidates[:2 * warrior_pairs]:
            put(v, "spawn warrior")

        # With a very small population, use surplus wheat and two available
        # Farmers to grow the workforce if a Warrior pair is not affordable.
        remaining = [
            v for v in villagers
            if id(v) not in assigned and v.steps_since_meal < 5
        ]
        if (
            population < 5
            and wheat_left >= 10 + min(population, 5)
            and len(remaining) >= 2
            and not any(assignments.get(id(v)) == "spawn warrior" for v in villagers)
        ):
            farmer_pair = [
                v for v in remaining
                if not self._is_warrior(v)
            ][:2]
            if len(farmer_pair) == 2:
                for v in farmer_pair:
                    put(v, "spawn farmer")

        # Route any remaining villagers to the Cave to maintain damage, except
        # those who are near a meal deadline and should stay to farm.
        for v in villagers:
            if id(v) in assigned:
                continue
            if v.steps_since_meal >= 3:
                put(v, "farm")
            else:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            # Return with enough time to travel and eat in the Village before
            # starvation can begin.
            if v.steps_since_meal >= 3:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```