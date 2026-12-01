The strategy keeps a small food-producing reserve when wheat is low, feeds the most hungry villagers first, and spends surplus wheat on warrior spawns. Healthy villagers are sent to attack; cave villagers return early enough to reach the Village and eat before starvation. Every component is explicitly assigned on every call. As Dragon retaliation and wheat availability are partly outside the strategy’s control, it prioritizes keeping villagers alive while sustaining attacks.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _number(component, attribute, default=0):
        try:
            return float(getattr(component, attribute, default) or 0)
        except (TypeError, ValueError):
            return float(default)

    @staticmethod
    def _is_farmer(component):
        return str(getattr(component, "role", "")).lower() == "farmer"

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        assign = environment.assign_group
        wheat = max(0, self._number(environment.farm, "wheat"))
        dragon_hp = max(0, self._number(environment.dragon, "hp"))
        assigned = set()

        # Feed the most urgent villagers first. Eating at four missed steps
        # leaves room for movement and uncertain action timing.
        hungry = sorted(
            (v for v in villagers if self._number(v, "steps_since_meal") >= 4),
            key=lambda v: (
                -self._number(v, "steps_since_meal"),
                self._number(v, "hp"),
            ),
        )
        meals = min(len(hungry), int(wheat))
        for villager in hungry[:meals]:
            assign(villager, "eat")
            assigned.add(id(villager))
        wheat_after_meals = max(0, wheat - meals)

        remaining = [v for v in villagers if id(v) not in assigned]

        # When the food reserve is low, keep one farmer working (or, if
        # necessary, the best available worker) rather than sending everyone
        # away from the farm.
        farm_reserve = None
        if wheat_after_meals < 12 and remaining:
            farmers = [v for v in remaining if self._is_farmer(v)]
            candidates = farmers or remaining
            farm_reserve = max(
                candidates,
                key=lambda v: self._number(v, "hp"),
            )
            assign(farm_reserve, "farm")
            assigned.add(id(farm_reserve))

        # Use surplus wheat for warriors. Do not spend the small reserve
        # needed to keep the population fed, and stop spawning when the
        # Dragon is close to being defeated.
        remaining = [v for v in villagers if id(v) not in assigned]
        spawn_budget = max(0, int(wheat_after_meals - 6))
        spawn_pairs = spawn_budget // 12 if dragon_hp > 6 else 0

        # Prefer using farmers for spawning, leaving existing warriors free
        # to fight.
        remaining.sort(key=lambda v: (not self._is_farmer(v), self._number(v, "hp")))
        spawn_count = min(spawn_pairs, len(remaining) // 2)
        for villager in remaining[: 2 * spawn_count]:
            assign(villager, "spawn warrior")
            assigned.add(id(villager))

        # If wheat is still scarce and no one has been left to farm, retain
        # one worker. Everyone else who is not eating, spawning, or farming
        # heads to the Cave.
        remaining = [v for v in villagers if id(v) not in assigned]
        if wheat_after_meals < 6 and remaining:
            farmers = [v for v in remaining if self._is_farmer(v)]
            candidates = farmers or remaining
            worker = max(candidates, key=lambda v: self._number(v, "hp"))
            assign(worker, "farm")
            assigned.add(id(worker))

        for villager in villagers:
            if id(villager) not in assigned:
                assign(villager, "cave")
                assigned.add(id(villager))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = self._number(villager, "steps_since_meal")
            hp = self._number(villager, "hp")

            # Returning at four missed meals allows for the one-step journey
            # home and a meal before the starvation threshold.
            if hunger >= 4 or hp <= 1:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```