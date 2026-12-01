The strategy keeps a small village food supply, feeds villagers before they reach the starvation threshold, and uses surplus wheat to spawn Warriors. Healthy Warriors are sent to attack as soon as possible; Cave villagers return to eat before they become dangerously hungry. Farmers stay in the Village to sustain the economy until a late or near-lethal push makes their damage more valuable. Every component is explicitly assigned on every call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _hunger(component):
        return int(getattr(component, "steps_since_meal", 0))

    @staticmethod
    def _hp(component):
        return int(getattr(component, "hp", 1))

    @staticmethod
    def _role(component):
        return str(getattr(component, "role", ""))

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))

        # Default every villager to farming; later decisions explicitly
        # overwrite the assignment where needed.
        for villager in villagers:
            self._assign(environment, villager, "farm")

        # Eat at five steps without a meal, so villagers can eat before
        # reaching the six-step starvation threshold.
        hungry = sorted(
            (v for v in villagers if self._hunger(v) >= 5),
            key=lambda v: self._hunger(v),
            reverse=True,
        )
        fed_now = set()
        for villager in hungry[:wheat]:
            self._assign(environment, villager, "eat")
            fed_now.add(id(villager))
        wheat_after_meals = max(0, wheat - len(fed_now))

        available = [v for v in villagers if id(v) not in fed_now]

        # Preserve some food for meals rather than spending the entire store
        # on spawning. Spawn Warriors when there are enough spare villagers
        # to operate the spawn group and keep at least one Farmer farming.
        reserve = max(4, math.ceil(len(villagers) / 3))
        farmers_left_farming = sum(
            1
            for v in available
            if self._role(v) == "Farmer" and self._hunger(v) < 3
        )
        spawn_candidates = [
            v for v in available
            if self._hunger(v) < 3 and self._hp(v) > 1
        ]
        spawn_candidates.sort(
            key=lambda v: (
                self._role(v) != "Warrior",  # Prefer Warriors as spawn workers.
                self._hunger(v),
            )
        )

        spawned_ids = set()
        if (
            wheat_after_meals >= 12 + reserve
            and len(spawn_candidates) >= 2
            and farmers_left_farming >= 1
            and len(available) >= 3
        ):
            for villager in spawn_candidates[:2]:
                self._assign(environment, villager, "spawn warrior")
                spawned_ids.add(id(villager))

        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 100)))
        late_push = step >= 20 or dragon_hp <= 35

        for villager in available:
            if id(villager) in spawned_ids:
                continue

            # Keep Farmers producing food unless the fight is urgent.
            if self._role(villager) == "Warrior":
                if self._hp(villager) > 1 and self._hunger(villager) < 4:
                    self._assign(environment, villager, "cave")
            elif late_push and self._hp(villager) > 1 and self._hunger(villager) < 4:
                self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 100)))

        # Estimate whether the currently healthy, fed villagers can finish
        # the Dragon this step. If so, let even a fragile villager contribute.
        potential_damage = sum(
            3 if self._role(v) == "Warrior" else 1
            for v in villagers
            if self._hunger(v) < 4 and self._hp(v) > 0
        )
        finishing_attack = dragon_hp <= potential_damage

        for villager in villagers:
            hunger = self._hunger(villager)
            hp = self._hp(villager)

            # Leave early enough to travel to the Village and eat in time.
            if hunger >= 4:
                self._assign(environment, villager, "village")
            elif hp <= 1 and not finishing_attack:
                # Preserve critically weak villagers when they cannot help
                # finish the Dragon immediately.
                self._assign(environment, villager, "village")
            else:
                # Keep attacks continuous to prevent Dragon regeneration.
                self._assign(environment, villager, "attack")
```