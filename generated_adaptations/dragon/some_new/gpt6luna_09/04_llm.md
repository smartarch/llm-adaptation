The main changes are to spawn Warriors whenever wheat and a pair of villagers allow it, while keeping only one Farmer back to sustain food production. Villagers in the Cave attack until they need time to return and eat; the strategy rotates them instead of sending everyone back together, reducing idle turns and Dragon regeneration. When the Dragon is close to defeat, it stops spending villagers on farming or spawning and sends the Village workforce to fight.

```py
import math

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
        finish_mode = dragon_hp <= 20

        # Eat while there is still time to travel and act without starving.
        hungry = [
            c for c in villagers
            if getattr(c, "steps_since_meal", 0) >= 4
        ]
        for c in hungry:
            self._assign(environment, c, "eat")

        available = [c for c in villagers if c not in hungry]
        farmers = [c for c in available if getattr(c, "role", "") == "Farmer"]

        # One Farmer is generally enough to maintain the food supply.
        # During the finishing push, send everyone to the Cave instead.
        farm_worker = None
        if not finish_mode and farmers:
            farm_worker = min(farmers, key=lambda c: getattr(c, "hp", 0))
            self._assign(environment, farm_worker, "farm")

        remaining = [c for c in available if c is not farm_worker]

        if finish_mode:
            for c in remaining:
                self._assign(environment, c, "cave")
            return

        # Spend wheat on as many Warrior spawns as possible while retaining
        # at least a small meal reserve. Each spawn needs two villagers.
        meal_reserve = max(1, population)
        affordable_spawns = max(0, (wheat - meal_reserve) // 12)
        spawn_count = min(len(remaining) // 2, affordable_spawns)
        spawner_count = spawn_count * 2

        for c in remaining[:spawner_count]:
            self._assign(environment, c, "spawn warrior")

        for c in remaining[spawner_count:]:
            self._assign(environment, c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        # Send back villagers who need to eat soon, or who are too injured
        # to safely remain in the Cave. Others continue attacking.
        for c in villagers:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            if hunger >= 4 or hp <= 1:
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```