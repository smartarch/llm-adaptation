The key is to make Warrior production dependable without parking the whole population in the Village: keep one worker farming, spawn from surplus wheat as soon as two villagers are available, and send the rest to attack. When wheat is low or there are no Warriors yet, bring enough Cave villagers back to restart production. Feed villagers before starvation becomes imminent, and send Cave villagers home with time to eat.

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
    def _in_village(v):
        return str(getattr(v, "location", "")).lower() == "village"

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))
        warrior_count = sum(1 for v in all_villagers if self._is_warrior(v))

        assignments = {}
        used = set()

        def put(v, group):
            assignments[id(v)] = group
            used.add(id(v))

        # Take meals from the current stock first. Returning cave villagers
        # at three missed steps gives them time to eat before starvation.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meals = min(wheat, len(hungry))
        for v in hungry[:meals]:
            put(v, "eat")
        wheat_left = wheat - meals

        available = [
            v for v in villagers
            if id(v) not in used and v.hp > 0
        ]

        # Maintain food production, but do not let farming delay spawning
        # when the first Warrior pair can be afforded.
        should_farm = wheat_left < 20 or warrior_count == 0
        if should_farm and available:
            farmers = [v for v in available if self._is_farmer(v)]
            worker = farmers[0] if farmers else available[0]

            # If only two people are present and there is enough wheat, use
            # both for the Warrior spawn rather than splitting the pair.
            can_spawn_now = wheat_left >= 12 and len(available) >= 2
            if not (warrior_count == 0 and can_spawn_now and len(available) <= 2):
                put(worker, "farm")

        available = [
            v for v in villagers
            if id(v) not in used and v.hp > 0
        ]

        # Spawn Warriors as soon as two villagers and 12 wheat are available.
        # Avoid reserving so much wheat that recruitment stalls.
        if wheat_left >= 12:
            pairs = min(wheat_left // 12, len(available) // 2)
            for v in available[: 2 * pairs]:
                put(v, "spawn warrior")

        # Any villager not needed for food or spawning joins the attack.
        for v in villagers:
            if id(v) not in used:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))
        warriors = sum(1 for v in everyone if self._is_warrior(v))
        village_count = sum(1 for v in everyone if self._in_village(v))

        # Keep a farmer and a pair of villagers available to spawn Warriors
        # when stocks permit. With no Warriors, return a small startup group.
        if warriors == 0 or wheat >= 12:
            target_village = 3
        else:
            target_village = 1

        return_slots = max(0, target_village - village_count)
        ordered = sorted(
            villagers,
            key=lambda v: (
                0 if v.steps_since_meal >= 3 else 1,
                -v.steps_since_meal,
                0 if self._is_farmer(v) else 1,
            ),
        )

        for v in ordered:
            if v.steps_since_meal >= 3:
                environment.assign_group(v, "village")
                if return_slots:
                    return_slots -= 1
            elif return_slots > 0:
                environment.assign_group(v, "village")
                return_slots -= 1
            else:
                environment.assign_group(v, "attack")
```