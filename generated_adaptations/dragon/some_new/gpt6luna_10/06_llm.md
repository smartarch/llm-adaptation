The previous version could spend the same wheat twice in its planning: meals are deducted when assigned, so a projected farm yield cannot make a spawn assignment valid this turn. This version bases recruitment on wheat still available after urgent meals, keeps a meal reserve, and always explicitly assigns every villager. It also recruits immediately when there are no Warriors, while preserving a farmer for food production when the population allows.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _age(component):
        return getattr(component, "steps_since_meal", 0)

    @staticmethod
    def _alive(component):
        return getattr(component, "hp", 0) > 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        # Assign urgent meals first; these assignments consume wheat now.
        eating_ids = set()
        for villager in sorted(
            (v for v in villagers if self._alive(v) and self._age(v) >= 5),
            key=self._age,
            reverse=True,
        ):
            if wheat <= 0:
                break
            self._assign(environment, villager, "eat")
            eating_ids.add(id(villager))
            wheat -= 1

        available = [
            v for v in villagers
            if id(v) not in eating_ids and self._alive(v)
        ]

        living_all = [
            v for v in list(environment.warriors) + list(environment.farmers)
            if self._alive(v)
        ]
        warriors_alive = [
            v for v in list(environment.warriors)
            if self._alive(v)
        ]

        # Hold back food for villagers likely to need a meal next turn.
        # Cave villagers at age 3+ are included because they may be returning.
        meal_reserve = sum(1 for v in living_all if self._age(v) >= 3)

        # Recruit promptly when there are no Warriors, otherwise build a
        # modest force without using wheat needed for imminent meals.
        target_warriors = 5
        need_warriors = (
            len(warriors_alive) == 0
            or (len(warriors_alive) < target_warriors and dragon_hp > 0)
        )

        spawn_pair = []
        if (
            need_warriors
            and dragon_hp > 0
            and step < 28
            and wheat >= 12 + meal_reserve
            and len(available) >= 2
        ):
            # With a larger group, leave at least one Farmer in the Village.
            farmers_available = [
                v for v in available if getattr(v, "role", "") == "Farmer"
            ]
            preserve_farmer = len(available) >= 3 and bool(farmers_available)

            candidates = sorted(
                available,
                key=lambda v: (
                    0 if getattr(v, "role", "") == "Warrior" else 1,
                    self._age(v),
                ),
            )
            if preserve_farmer:
                # Keep one Farmer out of the spawn pair to continue producing
                # wheat, unless doing so would make a pair impossible.
                preserved = min(farmers_available, key=self._age)
                candidates = [v for v in candidates if v is not preserved]
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]
                for villager in spawn_pair:
                    self._assign(environment, villager, "spawn warrior")

        spawn_ids = {id(v) for v in spawn_pair}

        # Choose a reliable food producer among villagers not spawning.
        remaining = [v for v in available if id(v) not in spawn_ids]
        farmers = [
            v for v in remaining if getattr(v, "role", "") == "Farmer"
        ]
        farm_keeper = min(farmers, key=self._age) if farmers else None

        for villager in villagers:
            if id(villager) in eating_ids or id(villager) in spawn_ids:
                continue

            if not self._alive(villager):
                self._assign(environment, villager, "farm")
            elif villager is farm_keeper:
                self._assign(environment, villager, "farm")
            elif self._age(villager) >= 4:
                # Staying in the Village lets this villager eat before
                # beginning another trip to the Cave.
                self._assign(environment, villager, "farm")
            else:
                self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if self._age(villager) >= 4:
                # Return early enough to reach the Village and eat before
                # reaching the starvation threshold.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```