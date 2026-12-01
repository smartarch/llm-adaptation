The main change is to avoid tying up a fixed share of the village in farming or keeping an overly large warrior target out of the fight. The policy feeds villagers who are due, farms only when stocks are low, and spends surplus wheat on warrior spawns as soon as there is a pair available. Everyone else attacks; cave villagers return at four steps since their last meal so they can eat safely in the Village.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _is_warrior(v):
        return str(v.role).lower().startswith("warrior")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))

        groups = {}
        used = set()

        def put(v, group):
            groups[id(v)] = group
            used.add(id(v))

        # Pay for meals first; never assign more eaters than available wheat.
        due = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meal_count = min(wheat, len(due))
        for v in due[:meal_count]:
            put(v, "eat")
        wheat_after_meals = wheat - meal_count

        available = [
            v for v in villagers
            if id(v) not in used and v.steps_since_meal < 5
        ]

        # Keep food production lean. One Farmer produces enough to support
        # a small group; add a second worker only when the stores are nearly
        # empty and a Farmer is not available.
        population = max(1, len(everyone))
        food_buffer = min(8, population)
        if wheat_after_meals < food_buffer and available:
            farmers = [
                v for v in available
                if not self._is_warrior(v)
            ]
            put(farmers[0] if farmers else available[0], "farm")

        # Use surplus wheat to produce Warriors in pairs. Retain only a small
        # food buffer so spawning does not consume the meals due next.
        available = [v for v in villagers if id(v) not in used]
        meal_buffer = min(population, 4)
        spendable = max(0, wheat_after_meals - meal_buffer)
        pairs = min(spendable // 12, len(available) // 2)

        # If there are no Warriors yet, prioritize the first spawn whenever
        # it is affordable.
        warriors = sum(1 for v in everyone if self._is_warrior(v))
        if warriors == 0 and wheat_after_meals >= 12 and len(available) >= 2:
            pairs = max(pairs, 1)
            pairs = min(pairs, len(available) // 2)

        for v in available[:2 * pairs]:
            put(v, "spawn warrior")

        # Combat remains the default: do not stop spawning or attacking just
        # because the Dragon is at low HP; it must be killed to win.
        for v in villagers:
            if id(v) not in used:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, groups[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```