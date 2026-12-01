The previous strategy reserved too many villagers for farming and too much wheat before recruiting, leaving too little damage output. This version keeps a small food-producing workforce, spends available surplus on warrior recruitment as soon as it can afford a pair, and sends the remaining healthy villagers to attack. Cave villagers return early enough to get home and eat before starvation; every component is assigned on each call. **Strategy cannot guarantee a win on every random outcome**, but it is tuned to prioritize sustained dragon damage while maintaining food production.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _age(villager):
        return int(getattr(villager, "steps_since_meal", 0))

    @staticmethod
    def _hp(villager):
        return int(getattr(villager, "hp", 1))

    @staticmethod
    def _role(villager):
        return str(getattr(villager, "role", "")).lower()

    @staticmethod
    def _valid_group(group_ids, name):
        for group_id in group_ids:
            if str(group_id).lower() == name.lower():
                return group_id
        return name

    def _assign(self, environment, villager, group_ids, name):
        environment.assign_group(
            villager,
            self._valid_group(group_ids, name),
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        all_farmers = list(environment.farmers)
        all_warriors = list(environment.warriors)
        population = max(len(all_farmers) + len(all_warriors), len(components))

        # Eat at age 5, before starvation begins. Assign all due villagers,
        # including when the reserve is low, so available food is prioritized.
        eaters = [v for v in components if self._age(v) >= 5]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in components if self._age(v) < 5]
        wheat_after_meals = max(0, wheat - len(eaters))

        # Keep a compact farming workforce. Build a reserve when wheat is low;
        # otherwise one farmer-equivalent supports ongoing meals.
        target_output = 10 if wheat_after_meals < 12 else 5

        # Villagers approaching their meal deadline stay in the Village.
        # Among the rest, prefer farmers for the high farm output.
        farm_candidates = sorted(
            remaining,
            key=lambda v: (
                0 if self._age(v) >= 4 else 1,
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )

        farm_workers = []
        farm_output = 0
        for villager in farm_candidates:
            if farm_output >= target_output:
                break
            farm_workers.append(villager)
            farm_output += 5 if self._role(villager) == "farmer" else 2

        farm_ids = {id(v) for v in farm_workers}
        for villager in farm_workers:
            self._assign(environment, villager, group_ids, "farm")

        spare = [v for v in remaining if id(v) not in farm_ids]

        # Assign spare villagers in pairs to warrior recruitment whenever
        # current wheat can pay the cost after accounting for this turn's meals.
        # Farmers are preferred as recruiters, preserving warriors for combat.
        spawn_candidates = sorted(
            spare,
            key=lambda v: (
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )
        wheat_left = wheat_after_meals

        while len(spawn_candidates) >= 2 and wheat_left >= 12:
            pair = spawn_candidates[:2]
            for villager in pair:
                self._assign(environment, villager, group_ids, "spawn warrior")
                spare.remove(villager)
            spawn_candidates = spawn_candidates[2:]
            wheat_left -= 12

        # Send all other healthy villagers to fight. Keep near-due villagers
        # home rather than risking starvation during the return trip.
        for villager in spare:
            if self._hp(villager) <= 1 or self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "farm")
            else:
                self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            role = self._role(villager)

            # Farmers are frailer and contribute less damage. Rotate them home
            # earlier; let healthy warriors remain in the Cave longer.
            return_age = 3 if role == "farmer" else 4

            if self._hp(villager) <= 1 or self._age(villager) >= return_age:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```