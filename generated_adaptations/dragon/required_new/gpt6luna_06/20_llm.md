The strategy should sustain food production without leaving too many villagers idle, recruit warriors whenever the wheat reserve can afford them, and keep sending surplus villagers to attack. It feeds villagers before starvation and rotates cave villagers home early enough to eat. Recruitment stops once the Dragon is near defeat or the 30-step limit is close, so the remaining workforce can focus on damage.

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
        village_warriors = sum(
            1 for v in warriors if str(getattr(v, "location", "")).lower() == "village"
        )

        # Feed the hungriest villagers first. Eating at age 4 leaves a margin
        # for any timing differences in the environment's step processing.
        hungry = sorted(
            (v for v in components if self._age(v) >= 4),
            key=self._age,
            reverse=True,
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in components if all(v is not e for e in eaters)]
        wheat_left = max(0, wheat - len(eaters))

        # In the final push, avoid spending a turn spawning or farming unless
        # villagers need to stay home to eat.
        endgame = step >= 24 or dragon_hp <= 20
        if endgame:
            for villager in remaining:
                if self._age(villager) >= 4:
                    self._assign(environment, villager, group_ids, "farm")
                else:
                    self._assign(environment, villager, group_ids, "cave")
            return

        # Normally retain one farmer in the Village, especially when food is
        # low. This generates enough wheat to support meals and future recruits.
        farm_worker = None
        farmers_here = [
            v for v in remaining
            if self._role(v) == "farmer" and self._age(v) < 4
        ]
        if farmers_here and wheat_left < 30:
            farm_worker = min(farmers_here, key=self._age)
        elif wheat_left < 12:
            candidates = [v for v in remaining if self._age(v) < 4]
            if candidates:
                farm_worker = min(
                    candidates,
                    key=lambda v: (
                        0 if self._role(v) == "farmer" else 1,
                        self._age(v),
                    ),
                )

        if farm_worker is not None:
            self._assign(environment, farm_worker, group_ids, "farm")

        spare = [
            v for v in remaining
            if v is not farm_worker and self._age(v) < 4
        ]

        # Recruit while the Dragon still needs substantial damage and there
        # is enough wheat for a pair. Keep a reserve for meals when possible.
        should_recruit = (
            step < 20
            and dragon_hp > 20
            and village_warriors < 12
        )
        if should_recruit:
            spawn_candidates = sorted(
                spare,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            reserve = min(3, wheat_left)
            while len(spawn_candidates) >= 2 and wheat_left - reserve >= 12:
                pair = spawn_candidates[:2]
                for villager in pair:
                    self._assign(environment, villager, group_ids, "spawn warrior")
                    spare.remove(villager)
                spawn_candidates = spawn_candidates[2:]
                wheat_left -= 12

        # All remaining eligible villagers move to the Cave.
        for villager in spare:
            self._assign(environment, villager, group_ids, "cave")

        # Any remaining villagers not eaten, farmed, spawned, or sent to the
        # Cave are near a meal deadline; keep them in the Village.
        assigned_ids = {
            id(v) for v in eaters
        }
        if farm_worker is not None:
            assigned_ids.add(id(farm_worker))
        assigned_ids.update(id(v) for v in spare)
        for villager in remaining:
            if id(villager) not in assigned_ids:
                self._assign(environment, villager, group_ids, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Leaving at age 4 gives the villager time to travel home and eat
            # before starvation makes them unable to deal damage.
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```