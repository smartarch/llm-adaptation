The policy needs to preserve a village workforce capable of farming and forming a two-villager spawn group; otherwise it can spend the whole game sending people to the Cave without producing Warriors. This version keeps those village slots available, spawns Warriors from wheat above a modest food reserve, and sends the rest to attack. It also sends hungry Cave villagers home early, and assigns meals only when the current wheat can pay for them.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _is_warrior(v):
        return str(v.role).lower().startswith("warrior")

    @staticmethod
    def _is_farmer(v):
        return str(v.role).lower().startswith("farmer")

    def _farmers_needed(self, population):
        # A Farmer produces 5 wheat per step; one meal per villager is needed
        # every six steps. This approximates the steady-state workforce.
        return max(1, (max(1, population) + 29) // 30)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        population = max(1, len(everyone))
        wheat = max(0, int(environment.farm.wheat))

        assignments = {}
        assigned = set()

        def put(v, group):
            assignments[id(v)] = group
            assigned.add(id(v))

        # Feed urgent villagers first, but never assign an unaffordable meal.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meals = min(wheat, len(hungry))
        for v in hungry[:meals]:
            put(v, "eat")
        wheat_after_meals = wheat - meals

        # Reserve one farmer-sized workforce, increasing it only for a large
        # population. Extra farming is useful when wheat is critically low.
        farmers_needed = self._farmers_needed(population)
        available = [
            v for v in villagers
            if id(v) not in assigned and v.steps_since_meal < 5
        ]
        farmers_here = [v for v in available if self._is_farmer(v)]
        other_workers = [v for v in available if not self._is_farmer(v)]

        if wheat_after_meals < max(8, population // 2):
            extra = 1
        else:
            extra = 0
        workers_to_assign = min(len(available), farmers_needed + extra)

        workers = farmers_here + other_workers
        for v in workers[:workers_to_assign]:
            put(v, "farm")

        # Use surplus wheat to spawn Warriors. Keep a limited reserve for
        # meals; do not stop recruiting merely because the Dragon is injured.
        available = [
            v for v in villagers
            if id(v) not in assigned and v.steps_since_meal < 5
        ]
        reserve = min(population, max(2, population // 3))
        spendable = max(0, wheat_after_meals - reserve)
        pairs = min(spendable // 12, len(available) // 2)

        # Ensure the first Warrior pair is produced as soon as it is affordable.
        warrior_count = sum(1 for v in everyone if self._is_warrior(v))
        if warrior_count == 0 and wheat_after_meals >= 12:
            pairs = max(pairs, min(1, len(available) // 2))

        for v in available[:2 * pairs]:
            put(v, "spawn warrior")

        # Anything not needed for food or spawning moves to the Cave to attack.
        for v in villagers:
            if id(v) not in assigned:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        population = max(1, len(everyone))

        village_count = sum(
            1 for v in everyone
            if str(getattr(v, "location", "")).lower() == "village"
        )
        village_hungry = sum(
            1 for v in everyone
            if str(getattr(v, "location", "")).lower() == "village"
            and v.steps_since_meal >= 4
        )

        # Keep enough villagers home for a farming worker and a spawn pair.
        # Add capacity for villagers already due to eat, since they cannot
        # spawn or farm on the step they eat.
        target_village = self._farmers_needed(population) + 2 + village_hungry
        return_slots = max(0, target_village - village_count)

        # Return the hungriest first, then use additional villagers to keep
        # the village staffed. Others attack every step.
        ordered = sorted(
            villagers,
            key=lambda v: (
                0 if v.steps_since_meal >= 3 else 1,
                -v.steps_since_meal,
                0 if self._is_farmer(v) else 1,
            ),
        )

        for v in ordered:
            if v.steps_since_meal >= 3 or return_slots > 0:
                environment.assign_group(v, "village")
                if return_slots > 0:
                    return_slots -= 1
            else:
                environment.assign_group(v, "attack")
```