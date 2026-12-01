The strategy prioritizes meals before villagers reach starvation, keeps enough villagers farming to support the population, and spends surplus wheat on warriors. Healthy villagers attack whenever they can; farmers rotate back to eat slightly earlier than warriors, helping stagger the attack and feeding cycles. Every villager is explicitly assigned on every call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _group_id(self, group_ids, name):
        """Return the exact valid group name, tolerating case differences."""
        for group_id in group_ids:
            if str(group_id).lower() == name.lower():
                return group_id
        return name

    def _assign(self, environment, component, group_ids, name):
        environment.assign_group(component, self._group_id(group_ids, name))

    @staticmethod
    def _role(component):
        return str(getattr(component, "role", "")).lower()

    @staticmethod
    def _age(component):
        return int(getattr(component, "steps_since_meal", 0))

    @staticmethod
    def _hp(component):
        return int(getattr(component, "hp", 1))

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        population = len(getattr(environment.farmers, [])) + len(
            getattr(environment.warriors, [])
        )
        population = max(population, len(components))

        # Feed villagers before they get close to the starvation threshold.
        urgent_eaters = [
            villager for villager in components
            if self._age(villager) >= 4 and wheat > 0
        ]
        for villager in urgent_eaters:
            self._assign(environment, villager, group_ids, "eat")

        available = [v for v in components if v not in urgent_eaters]

        # Keep enough farming capacity to cover the population's ongoing food
        # needs, while using a smaller workforce when the wheat reserve is high.
        if wheat < 10:
            target_output = math.ceil(population / 6) + 2
        elif wheat < 25:
            target_output = math.ceil(population / 6)
        else:
            target_output = 5 if any(
                self._role(v) == "farmer" for v in available
            ) else 2

        workers = sorted(
            available,
            key=lambda v: (
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )
        farm_workers = []
        farm_output = 0
        for villager in workers:
            if farm_output >= target_output:
                break
            farm_workers.append(villager)
            farm_output += 5 if self._role(villager) == "farmer" else 2

        for villager in farm_workers:
            self._assign(environment, villager, group_ids, "farm")

        spare = [v for v in available if v not in farm_workers]

        # Spawn only when the planned meals are accounted for and a reserve
        # remains. Prefer warriors for damage; create a farmer if the settlement
        # has no farmers and can afford the investment.
        planned_meals = len(urgent_eaters)
        spendable_wheat = max(0, wheat - planned_meals)
        reserve = max(4, math.ceil(population / 3))
        farmers = list(getattr(environment, "farmers", []))
        should_spawn_farmer = (
            len(farmers) == 0
            and spendable_wheat >= 10 + reserve
        )

        spawn_group = None
        spawn_cost = 0
        if should_spawn_farmer:
            spawn_group, spawn_cost = "spawn farmer", 10
        elif spendable_wheat >= 12 + reserve:
            spawn_group, spawn_cost = "spawn warrior", 12

        if spawn_group is not None and len(spare) >= 2:
            # Avoid assigning a villager who is already close to needing food.
            spawn_candidates = sorted(
                spare,
                key=lambda v: (self._age(v), -self._hp(v)),
            )
            pair = spawn_candidates[:2]
            if all(self._age(v) < 4 for v in pair):
                for villager in pair:
                    self._assign(environment, villager, group_ids, spawn_group)
                    spare.remove(villager)

        # Send healthy surplus villagers to the Cave; explicitly assign every
        # remaining villager, including those who should stay to work.
        for villager in spare:
            if self._hp(villager) > 1:
                self._assign(environment, villager, group_ids, "cave")
            else:
                self._assign(environment, villager, group_ids, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            age = self._age(villager)
            role = self._role(villager)

            # Farmers do less damage and have less health, so rotate them home
            # one step earlier. Warriors stay to attack longer.
            return_age = 3 if role == "farmer" else 4

            if self._hp(villager) <= 1 or age >= return_age:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```