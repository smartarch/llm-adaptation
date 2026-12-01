The repeated “no Warriors” failures suggest that villagers already in the Cave can prevent the Village from forming a spawn pair after the last Warrior dies. This version recalls Cave villagers whenever no living Warriors remain, then prioritizes the first Warrior spawn. After that, it recruits additional Warriors when affordable, keeps a Farmer working where possible, and sends fed villagers to attack. It also avoids a late-game recruitment cutoff that could leave the Dragon alive.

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

        living_warriors = [
            v for v in list(environment.warriors) if self._alive(v)
        ]
        no_warriors = not living_warriors

        # Feed the most urgent villagers before spending wheat on recruitment.
        eaten_ids = set()
        meals_due = sorted(
            (v for v in villagers if self._alive(v) and self._age(v) >= 5),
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

        all_living = [
            v for v in list(environment.warriors) + list(environment.farmers)
            if self._alive(v)
        ]
        meals_soon = sum(
            1 for v in all_living
            if self._age(v) >= 4 and id(v) not in eaten_ids
        )

        # When no Warriors remain, every available pair should be able to
        # form a spawn group. Otherwise preserve one Farmer for food.
        farm_keeper = None
        if not no_warriors:
            farmers = [v for v in ready if self._role(v) == "Farmer"]
            if farmers:
                farm_keeper = min(farmers, key=self._age)

        candidates = [v for v in ready if v is not farm_keeper]
        candidates.sort(
            key=lambda v: (
                0 if self._role(v) == "Warrior" else 1,
                self._age(v),
            )
        )

        # Recruit as many complete Warrior pairs as the current wheat balance
        # allows. The first pair has priority when the army is absent.
        if no_warriors:
            affordable_pairs = wheat // 12
        else:
            affordable_pairs = max(0, (wheat - meals_soon) // 12)

        if dragon_hp <= 0:
            affordable_pairs = 0

        pair_count = min(len(candidates) // 2, affordable_pairs, 3)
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
            elif villager is farm_keeper:
                self._assign(environment, villager, "farm")
            elif self._age(villager) >= 4:
                self._assign(environment, villager, "farm")
            elif no_warriors:
                # Stay and help accumulate wheat until a spawn pair is
                # affordable, rather than dispersing the startup workforce.
                self._assign(environment, villager, "farm")
            else:
                self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        living_warriors = [
            v for v in list(environment.warriors) if self._alive(v)
        ]
        no_warriors = not living_warriors

        for villager in components:
            if not self._alive(villager):
                self._assign(environment, villager, "cave")
            elif no_warriors:
                # Bring the workforce together so the Village can spawn a
                # replacement pair as soon as wheat is available.
                self._assign(environment, villager, "village")
            elif self._age(villager) >= 4:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```