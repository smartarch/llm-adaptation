The main change is to stop spending wheat on spawning when food is scarce, while avoiding an oversized farming workforce. Keep one villager farming for food, recruit warriors in pairs when wheat can cover the cost, and send the rest to attack. In the endgame, stop recruiting and let more villagers fight. Cave villagers turn back at meal age 3 so they have time to reach the Village and eat safely.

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
        farmers = list(environment.farmers)
        dragon_hp = int(getattr(environment.dragon, "hp", 100))
        endgame = step >= 20 or dragon_hp <= 30

        # Spend available food on the hungriest villagers first.
        due = sorted(
            (v for v in components if self._age(v) >= 5),
            key=self._age,
            reverse=True,
        )
        eaters = due[:wheat]
        for villager in eaters:
            self._assign(environment, villager, group_ids, "eat")

        remaining = [v for v in components if all(v is not e for e in eaters)]
        wheat_after_meals = max(0, wheat - len(eaters))

        # Villagers at age 4 must stay in the Village: they can eat next turn,
        # rather than risking a trip to the Cave and missing the meal deadline.
        due_soon = [v for v in remaining if self._age(v) >= 4]
        for villager in due_soon:
            self._assign(environment, villager, group_ids, "farm")

        available = [v for v in remaining if self._age(v) < 4]

        # Outside the endgame, retain one worker for food production. Prefer a
        # farmer; if there are none available, use another villager.
        farm_worker = None
        if available and not endgame:
            farm_worker = min(
                available,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            self._assign(environment, farm_worker, group_ids, "farm")

        spare = [v for v in available if v is not farm_worker]

        # Recruit warriors when there is enough wheat for a pair, but preserve
        # a small food buffer. Skip recruitment late so villagers can attack.
        reserve = 2
        can_spawn = not endgame and wheat_after_meals >= 12 + reserve
        if can_spawn:
            spawn_candidates = sorted(
                spare,
                key=lambda v: (
                    0 if self._role(v) == "farmer" else 1,
                    self._age(v),
                ),
            )
            while len(spawn_candidates) >= 2 and wheat_after_meals >= 12 + reserve:
                pair = spawn_candidates[:2]
                for villager in pair:
                    self._assign(environment, villager, group_ids, "spawn warrior")
                    spare.remove(villager)
                spawn_candidates = spawn_candidates[2:]
                wheat_after_meals -= 12

        # Send all remaining villagers to the Cave. Those who are near a meal
        # deadline were already assigned to stay in the Village above.
        for villager in spare:
            self._assign(environment, villager, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return by age 3 so the travel step still leaves time to eat in
            # the Village before starvation can begin.
            if self._age(villager) >= 3:
                self._assign(environment, villager, group_ids, "village")
            else:
                self._assign(environment, villager, group_ids, "attack")
```