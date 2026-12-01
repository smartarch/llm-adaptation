The key change is to keep Farmers in the Village instead of sending them into the Cave: they sustain the food supply and remain available to spawn replacement Warriors. When wheat permits, a pair spawns a Warrior while another Farmer keeps working; Village Warriors head to the Cave, and Cave villagers return early enough to eat. This should also address the no-initial-Warriors case by using available Farmers to start recruiting immediately.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.farmers) + len(environment.warriors)

        # Feed those most at risk first, and never assign an unaffordable meal.
        hungry = sorted(
            (
                (i, v) for i, v in enumerate(villagers)
                if getattr(v, "steps_since_meal", 0) >= 4
            ),
            key=lambda item: getattr(item[1], "steps_since_meal", 0),
            reverse=True,
        )
        eaten = set()
        for i, v in hungry:
            if wheat <= 0:
                break
            self._assign(environment, v, "eat")
            eaten.add(i)
            wheat -= 1

        available = [
            (i, v) for i, v in enumerate(villagers)
            if i not in eaten
        ]
        if not available:
            return

        farmer_pairs = [
            (i, v) for i, v in available
            if getattr(v, "role", "") == "Farmer"
        ]
        warriors = [
            (i, v) for i, v in available
            if getattr(v, "role", "") == "Warrior"
        ]

        # Preserve a meal for each existing villager before spending on
        # spawning. Farmers stay in the Village to keep food production and
        # recruitment available.
        can_spawn = wheat >= 12 + population and len(farmer_pairs) >= 2

        spawn_ids = set()
        if can_spawn:
            # If there are three or more Farmers, leave one to farm.
            spawn_candidates = farmer_pairs[1:] if len(farmer_pairs) >= 3 else farmer_pairs
            if len(spawn_candidates) >= 2:
                spawn_ids = {spawn_candidates[0][0], spawn_candidates[1][0]}

        for i, v in available:
            if i in spawn_ids:
                self._assign(environment, v, "spawn warrior")
            elif getattr(v, "role", "") == "Farmer":
                self._assign(environment, v, "farm")
            else:
                # Warriors, including newly spawned ones, head to the Cave.
                self._assign(environment, v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = getattr(villager, "steps_since_meal", 0)

            # Return early enough to travel to the Village before starvation.
            if hunger >= 3:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```