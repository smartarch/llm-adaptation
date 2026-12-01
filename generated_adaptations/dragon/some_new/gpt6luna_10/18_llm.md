The latest policy could prevent the first Warrior spawn by reserving too many villagers for farming, leaving fewer than the required pair available. This version guarantees that, when no Warriors exist, a spawn pair is considered before preserving a farm worker; if wheat is not yet sufficient, villagers stay to produce it. Once recruitment starts, it keeps a Farmer farming when practical, reserves wheat for near-term meals, and sends all other fed villagers to attack.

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

        all_living = [
            v for v in list(environment.warriors) + list(environment.farmers)
            if self._alive(v)
        ]
        living_warriors = [
            v for v in list(environment.warriors)
            if self._alive(v)
        ]
        no_warriors = not living_warriors

        # Eat before a villager reaches six consecutive unfed steps.
        eaten_ids = set()
        meals_due = sorted(
            (
                v for v in villagers
                if self._alive(v) and self._age(v) >= 5
            ),
            key=self._age,
            reverse=True,
        )
        for villager in meals_due:
            if wheat <= 0:
                break
            self._assign(environment, villager, "eat")
            eaten_ids.add(id(villager))
            wheat -= 1

        ready = [
            v for v in villagers
            if self._alive(v) and id(v) not in eaten_ids
        ]

        # A Cave villager at age 4 may soon need food, so keep a reserve for
        # those meals when recruiting an army is already underway.
        meal_reserve = sum(
            1 for v in all_living
            if self._age(v) >= 4 and id(v) not in eaten_ids
        )

        spawn_candidates = list(ready)

        if no_warriors:
            # Do not reserve a farmer at startup if that would break the
            # two-person spawn group. If wheat is still accumulating, keep
            # villagers farming rather than sending them away.
            should_spawn = (
                dragon_hp > 0
                and step < 29
                and len(spawn_candidates) >= 2
                and wheat >= 12
            )
            if should_spawn:
                spawn_candidates.sort(
                    key=lambda v: (
                        0 if self._role(v) == "Warrior" else 1,
                        self._age(v),
                    )
                )
                pair = spawn_candidates[:2]
                for villager in pair:
                    self._assign(environment, villager, "spawn warrior")
                pair_ids = {id(v) for v in pair}

                for villager in villagers:
                    if id(villager) in eaten_ids or id(villager) in pair_ids:
                        continue
                    self._assign(environment, villager, "farm")
            else:
                for villager in villagers:
                    if id(villager) not in eaten_ids:
                        self._assign(environment, villager, "farm")
            return

        # Recruit toward a sizeable attacking force, but only spend wheat
        # that remains after meals due soon have been protected.
        target_warriors = 8
        can_recruit = (
            dragon_hp > 0
            and step < 28
            and len(living_warriors) < target_warriors
        )

        farmers = [v for v in ready if self._role(v) == "Farmer"]
        farm_keeper = min(farmers, key=self._age) if farmers else None

        candidates = [
            v for v in ready
            if v is not farm_keeper
        ]
        candidates.sort(
            key=lambda v: (
                0 if self._role(v) == "Warrior" else 1,
                self._age(v),
            )
        )

        pair_count = 0
        if can_recruit:
            affordable_pairs = max(0, (wheat - meal_reserve) // 12)
            pair_count = min(len(candidates) // 2, affordable_pairs, 2)

        spawning = candidates[: 2 * pair_count]
        spawning_ids = {id(v) for v in spawning}
        for villager in spawning:
            self._assign(environment, villager, "spawn warrior")

        for villager in villagers:
            vid = id(villager)
            if vid in eaten_ids or vid in spawning_ids:
                continue
            if not self._alive(villager):
                self._assign(environment, villager, "farm")
            elif vid == id(farm_keeper):
                self._assign(environment, villager, "farm")
            elif self._age(villager) >= 4:
                # Stay in the Village until fed rather than starting a trip
                # that risks starvation.
                self._assign(environment, villager, "farm")
            else:
                self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if not self._alive(villager):
                self._assign(environment, villager, "cave")
            elif self._age(villager) >= 4:
                # Return before starvation, leaving time to eat in the Village.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```