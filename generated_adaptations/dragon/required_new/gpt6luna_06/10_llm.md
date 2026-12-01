The strategy below balances food production with rapid recruitment: it builds a small wheat reserve when supplies are low, then keeps a compact farm workforce and uses affordable pairs to spawn warriors. It prioritizes eating when wheat is available, rotates villagers home before they starve, and sends every other eligible villager to attack. No strategy can guarantee a win across every random retaliation outcome, but this avoids the earlier policy of sending villagers away while they were close to missing a meal.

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
    def _valid_group(group_ids, name):
        for group_id in group_ids:
            if str(group_id).lower() == name.lower():
                return group_id
        return name

    def _assign(self, environment, villager, group_ids, name):
        environment.assign_group(villager, self._valid_group(group_ids, name))

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        population = max(len(farmers) + len(warriors), len(components))

        # Use available wheat to feed the hungriest villagers first.
        meal_candidates = sorted(
            (v for v in components if self._age(v) >= 4),
            key=lambda v: self._age(v),
            reverse=True,
        )
        eaters = meal_candidates[:wheat]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in components if all(v is not e for e in eaters)]
        wheat_after_meals = max(0, wheat - len(eaters))

        # Build a reserve when wheat is scarce. Once supplies are adequate,
        # reduce farming to a small workforce so more villagers can fight.
        if wheat_after_meals < 12:
            target_output = 10
        else:
            target_output = max(5, (population + 5) // 6)

        # Keep villagers near a meal deadline in the Village; otherwise favor
        # farmers for their higher wheat output.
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

        farm_worker_ids = {id(v) for v in farm_workers}
        for villager in farm_workers:
            self._assign(environment, villager, group_ids, "farm")

        spare = [v for v in remaining if id(v) not in farm_worker_ids]
        wheat_left = wheat_after_meals

        # Recruit warriors whenever a pair and the required wheat are
        # available. Recruit a farmer only if the settlement has none.
        spawn_group = "spawn farmer" if not farmers else "spawn warrior"
        spawn_cost = 10 if spawn_group == "spawn farmer" else 12

        spawn_candidates = sorted(
            spare,
            key=lambda v: (
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )
        while len(spawn_candidates) >= 2 and wheat_left >= spawn_cost:
            pair = spawn_candidates[:2]
            for villager in pair:
                self._assign(environment, villager, group_ids, spawn_group)
                spare.remove(villager)
            spawn_candidates = spawn_candidates[2:]
            wheat_left -= spawn_cost

        # Villagers who still need to eat soon remain in the Village; all
        # others head to the Cave.
        for villager in spare:
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "farm")
            else:
                self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return early enough to travel home and eat before starvation.
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```