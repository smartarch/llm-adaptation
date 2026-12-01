The key changes are to reserve villagers for food production, recruit warriors as soon as wheat and a spare pair allow, and send Cave villagers back early enough to eat in the Village. Meals take priority over recruitment, and every villager is explicitly assigned on each call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _age(component):
        return getattr(component, "steps_since_meal", 0)

    @staticmethod
    def _alive(component):
        return getattr(component, "hp", 0) > 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        # Eat with a margin: villagers returning from the Cave need time to
        # travel, and wheat spent recruiting cannot be used for meals.
        meal_candidates = sorted(
            (v for v in villagers if self._age(v) >= 4),
            key=self._age,
            reverse=True,
        )
        eating = set()
        for villager in meal_candidates:
            if len(eating) >= wheat:
                break
            self._assign(environment, villager, "eat")
            eating.add(id(villager))

        available = [v for v in villagers if id(v) not in eating]
        wheat_after_meals = wheat - len(eating)

        # Keep a farmer producing food in the Village whenever possible.
        # This is the main safeguard against running out of wheat.
        farmers = [
            v for v in available
            if getattr(v, "role", "") == "Farmer"
        ]
        farm_keeper = None
        if farmers:
            farm_keeper = min(farmers, key=self._age)
        elif available:
            farm_keeper = min(available, key=self._age)

        # Reserve a pair for warrior recruitment if possible. Prefer Warriors
        # and avoid taking the farmer who is sustaining wheat production.
        candidates = [
            v for v in available
            if v is not farm_keeper and self._alive(v)
        ]
        candidates.sort(
            key=lambda v: (
                0 if getattr(v, "role", "") == "Warrior" else 1,
                self._age(v),
            )
        )

        active_warriors = sum(
            1 for v in list(environment.warriors)
            if self._alive(v) and self._age(v) < 6
        )
        target_warriors = math.ceil(dragon_hp / 3) if dragon_hp else 0

        # Account for meals that will soon be needed across both locations.
        all_villagers = list(environment.warriors) + list(environment.farmers)
        near_term_meals = sum(
            1 for v in all_villagers
            if self._alive(v) and self._age(v) >= 3
        )

        farm_yield = 0
        if farm_keeper is not None:
            farm_yield = (
                5 if getattr(farm_keeper, "role", "") == "Farmer" else 2
            )

        spawn_pair = []
        recruitment_wheat = 12
        has_time_to_use_recruit = step < 28

        if (
            dragon_hp > 0
            and has_time_to_use_recruit
            and active_warriors < target_warriors
            and len(candidates) >= 2
            and wheat_after_meals + farm_yield
            >= recruitment_wheat + min(near_term_meals, 2)
        ):
            spawn_pair = candidates[:2]
            for villager in spawn_pair:
                self._assign(environment, villager, "spawn warrior")

        spawn_ids = {id(v) for v in spawn_pair}
        for villager in available:
            if id(villager) in spawn_ids:
                continue
            if villager is farm_keeper:
                self._assign(environment, villager, "farm")
            else:
                # Send healthy villagers to contribute damage. Those nearing
                # starvation stay in the Village to eat on a following turn.
                if self._age(villager) >= 5:
                    self._assign(environment, villager, "farm")
                else:
                    self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return before the starvation limit so there is a turn to travel
            # and eat in the Village.
            if self._age(villager) >= 3:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```