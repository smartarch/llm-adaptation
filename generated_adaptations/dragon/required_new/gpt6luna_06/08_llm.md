The remaining losses are likely from spending too many villagers farming or holding back low-HP attackers, which slows damage enough for the 30-step limit. This version keeps just one villager farming, recruits warriors whenever a pair and 12 wheat are available, and sends all other healthy villagers to fight. Cave villagers return at meal age 4, and villagers in the Village eat at age 4 or later, allowing time to travel and eat before starvation. It also lets low-HP villagers continue attacking when they can still deal damage.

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
        environment.assign_group(
            villager,
            self._valid_group(group_ids, name),
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))

        # Feed before villagers reach the starvation limit. Eating while still
        # in the Village avoids losing a step to travel before taking a meal.
        eaters = [v for v in components if self._age(v) >= 4]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        available = [v for v in components if self._age(v) < 4]
        wheat_after_meals = max(0, wheat - len(eaters))

        # Maintain one worker to sustain food production without diverting
        # unnecessary villagers from recruitment and combat.
        farm_worker = None
        if available:
            farm_worker = min(
                available,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            self._assign(environment, farm_worker, group_ids, "farm")

        spare = [v for v in available if v is not farm_worker]

        # Use each eligible pair to recruit a warrior as soon as the wheat is
        # available; prioritize farmers as recruiters so warriors can fight.
        wheat_left = wheat_after_meals
        spawn_candidates = sorted(
            spare,
            key=lambda v: (
                0 if self._role(v) == "farmer" else 1,
                self._age(v),
            ),
        )

        while len(spawn_candidates) >= 2 and wheat_left >= 12:
            pair = spawn_candidates[:2]
            for villager in pair:
                self._assign(environment, villager, group_ids, "spawn warrior")
                spare.remove(villager)
            spawn_candidates = spawn_candidates[2:]
            wheat_left -= 12

        # All remaining healthy villagers head to the Cave to deal damage.
        for villager in spare:
            self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return with enough time to travel to the Village and eat before
            # starvation. Low HP alone is not a reason to forgo damage.
            if self._age(villager) >= 4:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```