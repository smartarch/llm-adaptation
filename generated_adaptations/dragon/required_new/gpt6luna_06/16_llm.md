The policy below keeps food production lean so more villagers can fight, but it prioritizes eating and sends cave villagers home early enough to reach the Village before starvation. It recruits warriors in pairs when wheat allows, and switches to an all-out attack when the Dragon is badly wounded or time is running short. Every villager is explicitly assigned on each call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _age(villager):
        return int(getattr(villager, "steps_since_meal", 0))

    @staticmethod
    def _role(villager):
        return str(getattr(villager, "role", "")).lower()

    @staticmethod
    def _group(group_ids, name):
        for group_id in group_ids:
            if str(group_id).lower() == name.lower():
                return group_id
        return name

    def _assign(self, environment, villager, group_ids, name):
        environment.assign_group(villager, self._group(group_ids, name))

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = int(getattr(environment.dragon, "hp", 100))
        endgame = step >= 23 or dragon_hp <= 25

        # Eat before the starvation threshold. Only assign as many eaters as
        # there is wheat to pay for their meals.
        hungry = sorted(
            (v for v in components if self._age(v) >= 5),
            key=lambda v: self._age(v),
            reverse=True,
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in components if all(v is not e for e in eaters)]
        wheat_left = max(0, wheat - len(eaters))

        # In the endgame, do not hold villagers back for farming or spawning.
        # Villagers already near a meal deadline stay home.
        if endgame:
            for villager in remaining:
                if self._age(villager) >= 4:
                    self._assign(environment, villager, group_ids, "farm")
                else:
                    self._assign(environment, villager, group_ids, "cave")
            return

        # Keep one farmer working where possible. If no farmer is available,
        # let another villager farm temporarily to maintain food production.
        farm_worker = None
        candidates = [v for v in remaining if self._age(v) < 4]
        if candidates:
            farm_worker = min(
                candidates,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            self._assign(environment, farm_worker, group_ids, "farm")

        spare = [v for v in remaining if v is not farm_worker]

        # Assign pairs to warrior recruitment as soon as the wheat is
        # available. Preserve a small food buffer instead of spending the
        # entire reserve on spawning.
        spawn_buffer = 3
        if wheat_left >= 12 + spawn_buffer and len(spare) >= 2:
            spawn_candidates = sorted(
                spare,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            pair = spawn_candidates[:2]
            for villager in pair:
                self._assign(environment, villager, group_ids, "spawn warrior")
                spare.remove(villager)

        # Close to a meal deadline, remain in the Village; otherwise go attack.
        for villager in spare:
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "farm")
            else:
                self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return at age 4: after the travel step, the villager can eat in
            # the Village before reaching the starvation threshold.
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```