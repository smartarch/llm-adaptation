The remaining miss suggests the strategy needs more damage in the late game. This version keeps the meal reserve and safe return timing, but lets healthy farmers join the attack when the Dragon is low on HP. It also allows every healthy, recently fed warrior to travel to the Cave, rather than restricting attackers based on role-specific assumptions.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _assign(environment, component, group_id):
        environment.assign_group(component, group_id)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp
        all_villagers = list(environment.farmers) + list(environment.warriors)

        # Feed villagers before they risk reaching six steps without a meal.
        due = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        fed_ids = set()
        for villager in due:
            if wheat < 1:
                break
            self._assign(environment, villager, "eat")
            wheat -= 1
            fed_ids.add(id(villager))

        remaining = [v for v in villagers if id(v) not in fed_ids]

        # Preserve food for meals expected next turn, including for Cave
        # villagers who are about to return to the Village.
        meals_to_reserve = sum(
            1
            for v in all_villagers
            if (
                (v.location == "Village" and v.steps_since_meal >= 3)
                or (v.location == "Cave" and v.steps_since_meal >= 4)
            )
        )

        farmer_count = sum(v.role == "Farmer" for v in all_villagers)
        candidates = [
            v for v in remaining
            if v.hp > 0 and v.steps_since_meal <= 2
        ]

        # Spawn warriors whenever food can cover both the cost and upcoming
        # meals; create a farmer only if the population has no farmers.
        spawn_group = None
        if dragon_hp > 0 and len(candidates) >= 2:
            if farmer_count == 0 and wheat >= 10 + meals_to_reserve:
                spawn_group = "spawn farmer"
            elif wheat >= 12 + meals_to_reserve:
                spawn_group = "spawn warrior"

        spawned_ids = set()
        if spawn_group is not None:
            candidates.sort(
                key=lambda v: (
                    v.role != "Farmer",
                    -v.hp,
                    v.steps_since_meal,
                )
            )
            for villager in candidates[:2]:
                self._assign(environment, villager, spawn_group)
                spawned_ids.add(id(villager))

        for villager in remaining:
            if id(villager) in spawned_ids:
                continue

            if dragon_hp > 0 and villager.hp > 0 and villager.steps_since_meal <= 2:
                if villager.role == "Warrior":
                    self._assign(environment, villager, "cave")
                elif dragon_hp <= 20:
                    # Use healthy farmers as extra attackers for the final push.
                    self._assign(environment, villager, "cave")
                else:
                    self._assign(environment, villager, "farm")
            else:
                self._assign(environment, villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp

        for villager in components:
            if dragon_hp <= 0:
                self._assign(environment, villager, "village")
            elif villager.steps_since_meal >= 4:
                # Return in time to eat safely in the Village.
                self._assign(environment, villager, "village")
            elif villager.hp <= 0:
                self._assign(environment, villager, "village")
            elif villager.role == "Warrior" or dragon_hp <= 20:
                self._assign(environment, villager, "attack")
            else:
                self._assign(environment, villager, "village")
```