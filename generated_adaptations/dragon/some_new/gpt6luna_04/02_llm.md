The strategy keeps villagers fed with a safety margin: villagers eat in the Village at four steps since their last meal, and Cave dwellers return before they become weak. It sends healthy Warriors to attack, preserves at least one Farmer for food production, and uses surplus Farmers in pairs to spawn Warriors when wheat is available beyond a reserve. As the deadline approaches or the Dragon is nearly defeated, it sends surplus Farmers to help finish the fight.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

        # Eat with a margin before starvation can begin.
        eaters = [c for c in components if c.steps_since_meal >= 4]
        for c in eaters:
            self._assign(environment, c, "eat")

        available = [c for c in components if c not in eaters]
        farmers = [c for c in available if c.role == "Farmer"]
        warriors = [c for c in available if c.role == "Warrior"]

        # Preserve a food producer unless the wheat supply is already ample
        # or an urgent final push is warranted.
        urgent = step >= 18 or environment.dragon.hp <= 12
        keep_farming = 0 if urgent and wheat >= 12 else (0 if wheat >= 40 else 1)
        keepers = farmers[:keep_farming]
        candidates = farmers[keep_farming:]

        # Spend only wheat above a food reserve, and use Farmer pairs to
        # spawn Warriors rather than taking existing Warriors away from combat.
        reserve = max(4, min(24, (population + 1) // 2))
        spawn_count = 0
        while len(candidates) >= 2 and wheat - 12 * (spawn_count + 1) >= reserve:
            pair = candidates[:2]
            candidates = candidates[2:]
            for c in pair:
                self._assign(environment, c, "spawn warrior")
            spawn_count += 1

        # Keep remaining Farmers producing food, unless the Dragon needs
        # an urgent extra attack force.
        for c in keepers + candidates:
            if dragon_alive and urgent and c not in keepers:
                self._assign(environment, c, "cave")
            else:
                self._assign(environment, c, "farm")

        # Warriors are the main attack force. Returnees can eat on arrival.
        for c in warriors:
            if dragon_alive and c.steps_since_meal < 4:
                self._assign(environment, c, "cave")
            else:
                self._assign(environment, c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0

        for c in components:
            if not dragon_alive:
                self._assign(environment, c, "village")
            elif c.steps_since_meal >= 4:
                # The one-step trip back leaves time to eat before starvation.
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```