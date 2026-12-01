The remaining losses suggest the strategy needs to put more damage on the Dragon, especially once it is weakened, instead of keeping every Farmer home indefinitely. This version keeps a Farmer farming when possible, uses pairs of Farmers to recruit Warriors early (including when the population is small), and sends non-farming villagers to the Cave. When the Dragon is near defeat, it sends the Village force to fight. Meals are assigned only when affordable, and Cave villagers turn back early enough to reach the Village before starving.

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
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))
        population = len(environment.farmers) + len(environment.warriors)
        warrior_count = len(environment.warriors)

        # Feed villagers who need a meal soon, only if the wheat is available.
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

        # Make a concentrated finishing push rather than leaving the
        # farming workforce idle at home while the Dragon is almost dead.
        if dragon_hp <= 40:
            for _, v in available:
                self._assign(environment, v, "cave")
            return

        farmers = [
            (i, v) for i, v in available
            if getattr(v, "role", "") == "Farmer"
        ]

        # A single Farmer provides a useful food baseline. When the
        # population is small, use a pair to spawn instead if affordable.
        can_spawn = (
            len(farmers) >= 2
            and warrior_count < 8
            and wheat >= 12 + population
        )

        farm_ids = set()
        spawn_ids = set()

        if can_spawn:
            if len(farmers) >= 3:
                # Keep one Farmer producing while the other two recruit.
                spawn_pair = farmers[1:3]
                farm_ids.add(farmers[0][0])
            else:
                # At small population, growing the force takes priority
                # over farming for this step.
                spawn_pair = farmers[:2]

            spawn_ids = {i for i, _ in spawn_pair}
        elif farmers:
            # Maintain one Farmer at home; send surplus villagers to fight.
            farm_ids.add(
                min(farmers, key=lambda item: getattr(item[1], "hp", 0))[0]
            )

        for i, v in available:
            if i in spawn_ids:
                self._assign(environment, v, "spawn warrior")
            elif i in farm_ids:
                self._assign(environment, v, "farm")
            else:
                self._assign(environment, v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = getattr(villager, "steps_since_meal", 0)
            if hunger >= 3:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```