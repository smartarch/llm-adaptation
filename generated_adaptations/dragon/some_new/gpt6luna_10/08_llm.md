The remaining end-of-game failures point to recruiting too cautiously and spending too many turns short of a force that can finish the Dragon. This version recruits Warriors aggressively when there are none, then grows the attacking force while preserving food when possible. It sends Cave villagers back before starvation and prioritizes meals over spawning. Every component is assigned explicitly on each call.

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

        all_villagers = [
            v for v in list(environment.warriors) + list(environment.farmers)
            if self._alive(v)
        ]
        warriors = [
            v for v in list(environment.warriors)
            if self._alive(v)
        ]

        # Feed villagers at risk first. Keep a little wheat for those who will
        # need food on the following turn, unless there are no Warriors yet.
        eating = set()
        meal_candidates = sorted(
            (v for v in villagers if self._alive(v) and self._age(v) >= 5),
            key=self._age,
            reverse=True,
        )
        for villager in meal_candidates:
            if wheat <= 0:
                break
            self._assign(environment, villager, "eat")
            eating.add(id(villager))
            wheat -= 1

        available = [
            v for v in villagers
            if self._alive(v) and id(v) not in eating
        ]

        no_warriors = len(warriors) == 0
        meal_reserve = sum(
            1 for v in all_villagers
            if self._age(v) >= 4 and id(v) not in eating
        )

        # Recruit a useful force early. In the no-Warrior case, prioritize
        # starting the army over the reserve; otherwise keep imminent meals
        # covered before spending wheat on recruitment.
        target_warriors = 7
        can_recruit = (
            dragon_hp > 0
            and step < 28
            and len(available) >= 2
            and (
                (no_warriors and wheat >= 12)
                or (
                    len(warriors) < target_warriors
                    and wheat >= 12 + meal_reserve
                )
            )
        )

        # Prefer spawning from Warriors, then Farmers. When possible, leave
        # one Farmer in the Village to keep producing food.
        spawn_pair = []
        if can_recruit:
            farmers = [
                v for v in available if getattr(v, "role", "") == "Farmer"
            ]
            preserve = None
            if len(available) >= 3 and farmers:
                preserve = min(farmers, key=self._age)

            candidates = sorted(
                (v for v in available if v is not preserve),
                key=lambda v: (
                    0 if getattr(v, "role", "") == "Warrior" else 1,
                    self._age(v),
                ),
            )

            # Recruit up to two Warriors per turn when the population and
            # wheat permit, but retain a food producer whenever practical.
            affordable_pairs = max(1, (wheat - (0 if no_warriors else meal_reserve)) // 12)
            recruit_count = min(len(candidates) // 2, affordable_pairs, 2)
            if no_warriors and recruit_count == 0 and len(candidates) >= 2 and wheat >= 12:
                recruit_count = 1

            for villager in candidates[: recruit_count * 2]:
                self._assign(environment, villager, "spawn warrior")
                spawn_pair.append(id(villager))

        remaining = [
            v for v in available if id(v) not in set(spawn_pair)
        ]

        # Keep one Farmer farming for a stable food supply. Warriors should
        # generally go to the Cave rather than work the farm.
        farmers_remaining = [
            v for v in remaining if getattr(v, "role", "") == "Farmer"
        ]
        farm_keeper = (
            min(farmers_remaining, key=self._age)
            if farmers_remaining
            else None
        )

        for villager in villagers:
            vid = id(villager)
            if vid in eating or vid in spawn_pair:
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
                # Travel back in time to eat before reaching the starvation
                # limit; villagers in the Village can eat on the next turn.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```