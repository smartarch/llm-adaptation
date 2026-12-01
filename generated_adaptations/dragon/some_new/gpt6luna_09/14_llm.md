I’ll change the policy to maintain a small, population-scaled farming workforce, while spawning Warriors whenever a pair is available and wheat remains for meals. Unlike the previous version, it won’t impose a fixed low cap on Warriors, and it will continue attacking with every non-farming villager. Feeding is limited to affordable meals, and Cave villagers return early enough to travel back before starving.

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
        farmers_all = list(environment.farmers)
        warriors_all = list(environment.warriors)
        population = len(farmers_all) + len(warriors_all)
        warrior_count = len(warriors_all)

        # Feed the most urgent villagers first, never requesting an
        # unaffordable meal.
        hungry = sorted(
            (
                (i, v) for i, v in enumerate(villagers)
                if getattr(v, "steps_since_meal", 0) >= 5
            ),
            key=lambda item: getattr(item[1], "steps_since_meal", 0),
            reverse=True,
        )
        eaten = set()
        for i, v in hungry:
            if wheat < 1:
                break
            self._assign(environment, v, "eat")
            eaten.add(i)
            wheat -= 1

        available_ids = [i for i in range(len(villagers)) if i not in eaten]
        if not available_ids:
            return

        # One Farmer can produce enough food for about 30 villagers'
        # regular meals. Add another worker when the reserve is running low.
        target_farmers = max(1, (population + 29) // 30)
        if wheat < population:
            target_farmers += 1

        local_farmer_ids = [
            i for i in available_ids
            if getattr(villagers[i], "role", "") == "Farmer"
        ]
        local_farmer_ids.sort(key=lambda i: getattr(villagers[i], "hp", 0))

        # Keep the food supply going, but let a small population temporarily
        # use its spare Farmers to create the initial Warrior force.
        farm_ids = []
        if local_farmer_ids:
            if population >= 5 or wheat < 12 + population:
                farm_ids = local_farmer_ids[:min(target_farmers, len(local_farmer_ids))]

        for i in farm_ids:
            self._assign(environment, villagers[i], "farm")

        candidates = [i for i in available_ids if i not in set(farm_ids)]

        # Keep meals available for villagers likely to need them next turn.
        # Include the current residents of both locations, as Cave villagers
        # returning now may need to eat shortly after arriving.
        due_soon = sum(
            1 for v in farmers_all + warriors_all
            if getattr(v, "steps_since_meal", 0) >= 4
        )
        meal_reserve = max(1, due_soon)

        # Focus on recruiting until a useful Warrior force exists. Continue
        # replacing losses; do not use a fixed cap that can leave the Dragon
        # unchallenged after casualties.
        can_spawn = (
            len(candidates) >= 2
            and wheat >= 12 + meal_reserve
            and (warrior_count < 10 or warrior_count == 0)
        )

        spawn_ids = candidates[:2] if can_spawn else []
        for i in spawn_ids:
            self._assign(environment, villagers[i], "spawn warrior")

        spawned = set(spawn_ids)
        for i in candidates:
            if i not in spawned:
                self._assign(environment, villagers[i], "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = getattr(villager, "steps_since_meal", 0)

            # One step is needed to travel back; leave at hunger four so
            # there is still time to eat before reaching six.
            if hunger >= 4:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```