The main adjustment is to avoid over-farming and avoid sending villagers back to the Cave just before they need food. The strategy keeps a small farm workforce, recruits warriors from spare villagers when there is enough wheat, and sends other eligible villagers to attack. Cave villagers return at meal age 4; villagers who arrive home then get assigned to eat at age 5, before starvation begins.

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
        villagers = list(components)
        eaters = []

        # Feed villagers who are due, limited by the food actually available.
        due = sorted(
            (v for v in villagers if self._age(v) >= 5),
            key=lambda v: self._age(v),
            reverse=True,
        )
        for villager in due[:wheat]:
            self._assign(environment, villager, group_ids, "eat")
            eaters.append(villager)

        remaining = [v for v in villagers if all(v is not e for e in eaters)]
        wheat_left = max(0, wheat - len(eaters))

        # Keep one farmer-equivalent working. Add a second worker only when
        # there is no food reserve, to reduce the risk of villagers going hungry.
        farmer_equivalent = 0
        if wheat_left < 3:
            target_output = 7
        else:
            target_output = 5

        farm_candidates = sorted(
            remaining,
            key=lambda v: (
                0 if self._age(v) >= 4 else 1,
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
            farmer_equivalent += 1

        for villager in farm_workers:
            self._assign(environment, villager, group_ids, "farm")

        farm_ids = {id(v) for v in farm_workers}
        spare = [v for v in remaining if id(v) not in farm_ids]

        # Spend only wheat above a small meal reserve. Prefer using farmers to
        # spawn so that warriors are available to fight.
        wheat_left = max(0, wheat_left - output)
        reserve = 3
        spawn_candidates = sorted(
            spare,
            key=lambda v: (
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )

        # Spawn a farmer only if none exist; otherwise prioritize warriors.
        has_farmer = any(
            self._role(v) == "farmer"
            for v in list(environment.farmers)
        )
        spawn_name = "spawn warrior" if has_farmer else "spawn farmer"
        spawn_cost = 12 if has_farmer else 10

        while len(spawn_candidates) >= 2 and wheat_left >= spawn_cost + reserve:
            pair = spawn_candidates[:2]
            for villager in pair:
                self._assign(environment, villager, group_ids, spawn_name)
                spare.remove(villager)
            spawn_candidates = spawn_candidates[2:]
            wheat_left -= spawn_cost

        # Villagers nearing their meal deadline stay in the Village; others
        # travel to the Cave and attack on arrival.
        for villager in spare:
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "farm")
            else:
                self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Returning at age 4 allows the villager to travel home and eat
            # on the following Village assignment before reaching starvation.
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```