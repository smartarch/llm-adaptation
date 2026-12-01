The main issue with the no-Warriors case is that preserving a Farmer can leave fewer than two villagers available to form the first spawn pair. This version allows that first pair to recruit immediately, then keeps a Farmer farming when the remaining population permits. It also recruits in pairs only when the available wheat covers the cost, while sending villagers to attack as soon as they are not needed for meals or spawning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _alive(component):
        return getattr(component, "hp", 0) > 0

    @staticmethod
    def _age(component):
        return getattr(component, "steps_since_meal", 0)

    @staticmethod
    def _role(component):
        return getattr(component, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        all_warriors = list(environment.warriors)
        alive_warriors = [v for v in all_warriors if self._alive(v)]
        no_warriors = not alive_warriors

        # Eat before the starvation threshold. Track the spend so spawning
        # cannot claim wheat already committed to meals.
        eaten = set()
        meal_candidates = sorted(
            (v for v in villagers if self._alive(v) and self._age(v) >= 5),
            key=self._age,
            reverse=True,
        )
        for villager in meal_candidates:
            if wheat <= 0:
                break
            self._assign(environment, villager, "eat")
            eaten.add(id(villager))
            wheat -= 1

        available = [
            v for v in villagers
            if self._alive(v) and id(v) not in eaten
        ]

        # Keep the first warrior pair moving as soon as it is affordable.
        # Once a force exists, retain a meal reserve for villagers who will
        # soon need food.
        imminent_meals = sum(
            1
            for v in list(environment.warriors) + list(environment.farmers)
            if self._alive(v)
            and self._age(v) >= 4
            and id(v) not in eaten
        )
        reserve = 0 if no_warriors else imminent_meals

        target_warriors = 8
        should_recruit = (
            dragon_hp > 0
            and step < 28
            and len(alive_warriors) < target_warriors
        )

        # For the first recruit, do not set aside a Farmer if that would make
        # it impossible to form the required two-villager spawn group.
        preserve_farmer = None
        farmers = [v for v in available if self._role(v) == "Farmer"]
        if not no_warriors and len(available) >= 3 and farmers:
            preserve_farmer = min(farmers, key=self._age)

        candidates = sorted(
            (v for v in available if v is not preserve_farmer),
            key=lambda v: (
                0 if self._role(v) == "Warrior" else 1,
                self._age(v),
            ),
        )

        spawn_count = 0
        if should_recruit and len(candidates) >= 2:
            affordable_pairs = max(0, (wheat - reserve) // 12)
            # Assign in complete pairs; each pair spawns one Warrior.
            spawn_count = min(len(candidates) // 2, affordable_pairs, 2)

        spawning = set()
        for villager in candidates[: 2 * spawn_count]:
            self._assign(environment, villager, "spawn warrior")
            spawning.add(id(villager))

        remaining = [
            v for v in available if id(v) not in spawning
        ]
        remaining_farmers = [
            v for v in remaining if self._role(v) == "Farmer"
        ]
        farm_keeper = (
            min(remaining_farmers, key=self._age)
            if remaining_farmers
            else None
        )

        # Explicitly assign every villager, including any not selected above.
        for villager in villagers:
            vid = id(villager)
            if vid in eaten or vid in spawning:
                continue
            if not self._alive(villager):
                self._assign(environment, villager, "farm")
            elif villager is farm_keeper:
                self._assign(environment, villager, "farm")
            elif self._age(villager) >= 4:
                self._assign(environment, villager, "farm")
            else:
                self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if not self._alive(villager):
                self._assign(environment, villager, "cave")
            elif self._age(villager) >= 4:
                # Return with time to reach the Village and eat before the
                # starvation limit.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```