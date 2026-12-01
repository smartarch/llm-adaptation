**Strategy description:**

- **Eating priority:** Any villager with `steps_since_meal >= 4` is sent to eat (in the village) or sent back to the village (from the cave) so they never starve (which would happen after 6 steps).
- **Cave assignment:** Healthy warriors/farmers in the cave keep attacking the Dragon (`attack` group) to kill it fast; starving ones (or badly wounded ones) go back to the `village` group to recover and eat.
- **Village assignment:**
  - Starving villagers (`steps_since_meal >= 4`) → `eat` (1 wheat each).
  - If the Dragon is still strong and wheat is plentiful, pairs of villagers are put into `spawn warrior` (prefer warriors as attackers) or `spawn farmer` to grow the population.
  - A portion of healthy villagers (mostly warriors, some farmers) is sent to the `cave` to attack; the rest stay in `farm` to produce wheat (needed for meals and spawning).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        eaters = [c for c in components if c.steps_since_meal >= 4]
        rest = [c for c in components if c.steps_since_meal < 4]

        # Everyone starving eats first
        for c in eaters:
            environment.assign_group(c, "eat")
        wheat -= len(eaters) * 1

        # Count how many villagers are already in the cave / coming
        cave_villagers = [v for v in environment.warriors + environment.farmers
                          if v.location == "Cave"]
        need_attackers = max(0, dragon_hp // 3 - len(cave_villagers) + 2)

        # Spawn new villagers if we can afford it and Dragon is still alive
        spawners = []
        while len(rest) >= 2 and wheat >= 12 and need_attackers > len(spawners) // 2 + 2:
            spawners.append(rest.pop(0))
            spawners.append(rest.pop(0))
            wheat -= 12

        # Send mostly warriors to the cave, farmers farm
        going_cave = []
        remaining = []
        for c in rest:
            if need_attackers > len(going_cave) and c.hp >= 3:
                going_cave.append(c)
            else:
                remaining.append(c)

        for c in going_cave:
            environment.assign_group(c, "cave")
        for c in spawners:
            environment.assign_group(c, "spawn warrior")
        for c in remaining:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                # Must go back to village to eat before starving
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                # Too weak to fight effectively, recover in village
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```