The strategy now recruits warriors early, but caps recruitment rather than sacrificing too much time to spawning. It maintains a small farming presence, uses available wheat for meals and warrior recruitment, and sends surplus villagers to fight. When the Dragon is wounded or the population already has a strong warrior force, it stops recruiting and prioritizes attacks. Cave villagers return at age 4, leaving time to travel home and eat.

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
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 100)))
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        warrior_count = len(warriors)

        # Feed the hungriest villagers first, never assigning more meals than
        # the observed wheat stock can pay for.
        hungry = sorted(
            (v for v in components if self._age(v) >= 5),
            key=self._age,
            reverse=True,
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in components if all(v is not e for e in eaters)]
        wheat_left = max(0, wheat - len(eaters))

        # Keep near-due villagers in the Village so they can eat before
        # starvation. At age 4, farming also produces food for their next turn.
        due_soon = [v for v in remaining if self._age(v) >= 4]
        for villager in due_soon:
            self._assign(environment, villager, group_ids, "farm")

        available = [v for v in remaining if self._age(v) < 4]

        # Maintain only a compact farm workforce. At low food stocks, add
        # workers until the Village has useful production for the next turn.
        if wheat_left < 6:
            target_output = 10
        else:
            target_output = 5

        farm_candidates = sorted(
            available,
            key=lambda v: (
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )

        farm_workers = []
        output = 0
        for villager in farm_candidates:
            if output >= target_output:
                break
            farm_workers.append(villager)
            output += 5 if self._role(villager) == "farmer" else 2

        for villager in farm_workers:
            self._assign(environment, villager, group_ids, "farm")

        farm_ids = {id(v) for v in farm_workers}
        spare = [v for v in available if id(v) not in farm_ids]

        # Recruit early while warriors are still needed. Stop recruiting once
        # there is a useful force or the Dragon is sufficiently weakened.
        recruit = (
            step < 10
            and dragon_hp > 45
            and warrior_count < 8
        )

        if recruit:
            candidates = sorted(
                spare,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            # A pair costs 12 wheat. Do not hold back more than two villagers
            # for recruitment when the available reserve is limited.
            while len(candidates) >= 2 and wheat_left >= 12:
                pair = candidates[:2]
                for villager in pair:
                    self._assign(environment, villager, group_ids, "spawn warrior")
                    spare.remove(villager)
                candidates = candidates[2:]
                wheat_left -= 12

        for villager in spare:
            self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return early enough to travel to the Village and eat safely.
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```