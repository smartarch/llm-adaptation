The repeated failures suggest the strategy was not reliably maintaining a pair of villagers in the Village to spawn warriors. This version treats food, a farming worker, and a spawn pair as explicit priorities: it feeds villagers who are due, sends cave villagers home when meals are approaching, and returns villagers to the Village when needed to form a spawn group. It keeps spawning warriors whenever wheat allows and sends other available villagers to attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _is_warrior(villager):
        return str(villager.role).lower().startswith("warrior")

    @staticmethod
    def _is_farmer(villager):
        return str(villager.role).lower().startswith("farmer")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))

        assignments = {}
        assigned = set()

        def put(villager, group):
            assignments[id(villager)] = group
            assigned.add(id(villager))

        # Feed before making any other use of wheat.
        due_to_eat = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meals = min(wheat, len(due_to_eat))
        for villager in due_to_eat[:meals]:
            put(villager, "eat")
        wheat_left = wheat - meals

        population = len(all_villagers)
        due_soon = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        # Keep a small meal buffer, but do not allow a large reserve to
        # prevent warrior production indefinitely.
        meal_reserve = min(due_soon, max(1, population // 3))

        available = [
            v for v in villagers
            if id(v) not in assigned and v.steps_since_meal < 4
        ]
        warriors_alive = sum(1 for v in all_villagers if self._is_warrior(v))

        # Spawn in pairs whenever affordable. There is deliberately no
        # low-Dragon-HP cutoff: combat continues until the Dragon is dead.
        spawn_pairs = min(
            max(0, (wheat_left - meal_reserve) // 12),
            len(available) // 2,
        )
        if warriors_alive == 0 and wheat_left >= 12:
            spawn_pairs = max(spawn_pairs, min(1, len(available) // 2))

        for villager in available[: 2 * spawn_pairs]:
            put(villager, "spawn warrior")

        # Maintain a farmer when food is low. Prefer a Farmer; if none is
        # available, assign another healthy villager to farm.
        available = [
            v for v in villagers
            if id(v) not in assigned and v.steps_since_meal < 4
        ]
        village_farmers = [
            v for v in environment.farmers
            if str(getattr(v, "location", "Village")).lower() == "village"
        ]
        needs_farmer = wheat_left < max(12, population * 2) or not village_farmers
        if needs_farmer and available:
            farmer_candidates = [v for v in available if self._is_farmer(v)]
            worker = farmer_candidates[0] if farmer_candidates else available[0]
            put(worker, "farm")

        # All other villagers travel to the Cave to fight.
        for villager in villagers:
            if id(villager) not in assigned:
                put(villager, "cave")

        for villager in villagers:
            environment.assign_group(villager, assignments[id(villager)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(environment.farm.wheat))

        village_count = sum(
            1
            for v in list(environment.warriors) + list(environment.farmers)
            if str(getattr(v, "location", "")).lower() == "village"
        )
        village_farmers = sum(
            1
            for v in environment.farmers
            if str(getattr(v, "location", "")).lower() == "village"
        )

        # Send villagers back before hunger becomes dangerous. Keep enough
        # people in the Village to form spawn pairs when there is wheat.
        need_spawn_pair = wheat >= 12 and village_count < 2
        need_farmer = wheat < 12 and village_farmers == 0

        return_count = max(0, 2 - village_count) if need_spawn_pair else 0
        for villager in sorted(
            villagers,
            key=lambda v: (
                0 if v.steps_since_meal >= 3 else 1,
                0 if self._is_farmer(v) else 1,
            ),
        ):
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
                if return_count:
                    return_count -= 1
            elif need_farmer and self._is_farmer(villager):
                environment.assign_group(villager, "village")
                need_farmer = False
            elif return_count:
                environment.assign_group(villager, "village")
                return_count -= 1
            else:
                environment.assign_group(villager, "attack")
```