The recurring failure is consistent with a startup bottleneck: when there are no Warriors and too little wheat to spawn, sending villagers to the Cave can leave fewer than two in the Village to farm and form a spawn pair. This version keeps the Village workforce together until the first Warrior can be spawned, then prioritizes getting attackers to the Cave. It recruits only when the current wheat can actually pay for the spawn, and reserves meals for villagers nearing starvation.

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

        all_villagers = list(environment.warriors) + list(environment.farmers)
        alive_warriors = [
            v for v in environment.warriors if self._alive(v)
        ]
        no_warriors = not alive_warriors

        # Use available wheat for meals first, starting with the most urgent.
        eaten = set()
        urgent = sorted(
            (
                v for v in villagers
                if self._alive(v) and self._age(v) >= 5
            ),
            key=self._age,
            reverse=True,
        )
        for villager in urgent:
            if wheat < 1:
                break
            self._assign(environment, villager, "eat")
            eaten.add(id(villager))
            wheat -= 1

        ready = [
            v for v in villagers
            if self._alive(v) and id(v) not in eaten
        ]

        # When there are no Warriors, keep the Village workforce together:
        # otherwise villagers can leave before enough wheat and a spawn pair
        # are available. Once wheat reaches the spawn cost, create the first
        # Warrior as soon as a pair is available.
        if no_warriors:
            if dragon_hp > 0 and wheat >= 12 and len(ready) >= 2 and step < 29:
                pair = sorted(
                    ready,
                    key=lambda v: (
                        0 if self._role(v) == "Warrior" else 1,
                        self._age(v),
                    ),
                )[:2]
                for villager in pair:
                    self._assign(environment, villager, "spawn warrior")
                pair_ids = {id(v) for v in pair}
                for villager in villagers:
                    if id(villager) in eaten or id(villager) in pair_ids:
                        continue
                    self._assign(environment, villager, "farm")
            else:
                for villager in villagers:
                    if id(villager) not in eaten:
                        self._assign(environment, villager, "farm")
            return

        # Keep a modest food reserve for villagers who will need to eat soon.
        meal_reserve = sum(
            1 for v in all_villagers
            if self._alive(v)
            and self._age(v) >= 4
            and id(v) not in eaten
        )

        # Recruit one pair per turn when affordable. This builds damage output
        # quickly without spending wheat already needed for imminent meals.
        living_warriors = len(alive_warriors)
        target_warriors = 8
        can_spawn = (
            dragon_hp > 0
            and step < 27
            and living_warriors < target_warriors
            and wheat >= 12 + meal_reserve
            and len(ready) >= 2
        )

        spawning = []
        if can_spawn:
            farmers = [v for v in ready if self._role(v) == "Farmer"]
            # Preserve one Farmer as a food producer if there are enough
            # villagers to recruit without using them.
            preserve = None
            if len(ready) >= 3 and farmers:
                preserve = min(farmers, key=self._age)

            candidates = sorted(
                (v for v in ready if v is not preserve),
                key=lambda v: (
                    0 if self._role(v) == "Warrior" else 1,
                    self._age(v),
                ),
            )
            if len(candidates) >= 2:
                spawning = candidates[:2]
                for villager in spawning:
                    self._assign(environment, villager, "spawn warrior")

        spawning_ids = {id(v) for v in spawning}
        remaining = [
            v for v in ready if id(v) not in spawning_ids
        ]
        farmers_remaining = [
            v for v in remaining if self._role(v) == "Farmer"
        ]
        farm_keeper = (
            min(farmers_remaining, key=self._age)
            if farmers_remaining
            else None
        )

        for villager in villagers:
            vid = id(villager)
            if vid in eaten or vid in spawning_ids:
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
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```