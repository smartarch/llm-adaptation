## Diagnosis

I haven't been able to verify these changes in the simulator, and the last several versions all scored 0%, so I'll say plainly what I think is wrong.

1. **Farmers were sent into the cave.** Each dragon attack has a 40% chance to deal 1 damage to every villager in the cave, and a 20% chance to eat one. Farmers have 4 HP, so they die quickly in the cave. They also deal only 1 damage per attack, so they add little to the kill.
2. **Wheat was spent without a reserve.** Spawning used wheat that meals needed, which caused the starvation failure at `initial_wheat=15`.
3. **Warriors were not reliably available.** Several failures are "no warriors at step N, no spawn within 5 steps," which means the spawn logic did not prioritize rebuilding the warrior force once it was depleted.

## Changes

**Division of labor:** Warriors attack. Farmers farm and supply wheat for meals and spawning. A farmer only leaves the farm to form a spawn pair when there is spare wheat and another farmer is still producing.

**Village phase**
- **Feed first**, most urgent first. Villagers at 3 or more steps are fed when wheat allows. Villagers at 1 or 2 steps are fed when wheat is above a reserve of half the population, rounded up.
- **Spawn warriors** whenever the wheat left after meals covers the 12 cost plus the reserve. Pairs are taken from idle farmers first, and at least one farmer always keeps farming.
- **Launch:** healthy, recently fed warriors go to the cave. All farmers stay home.

**Cave phase**
- Warriors attack by default.
- Warriors retreat at 3 steps since eating or at 1 HP.
- Any farmer that reaches the cave is sent back to the village.

**Caveat:** The thresholds are reasoned, not measured. If the win rate is still 0%, the next step is to log the warrior count per step in the simulator to see whether spawning or attacking is the bottleneck.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency: steps >= URGENT_FEED always, steps >= 1 when wheat is above reserve.
      - Spawn warriors from idle farmer pairs while leftover wheat covers the cost plus reserve.
      - Keep at least one farmer farming at all times.
      - Healthy, recently fed warriors go to the cave; farmers stay home.
    Cave:
      - Warriors attack; retreat at RETREAT_AT steps since meal or at 1 HP.
      - Farmers are sent home (they are too fragile for the dragon's area attack).
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 3
    RETREAT_AT = 3
    SPAWN_COST = 12
    SPAWN_LAST_STEP = 20
    LAUNCH_STEP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}
        reserve = max(1, math.ceil(n / 2))

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, most urgent first.
        budget = wheat
        for i in order:
            if budget < 1:
                break
            s = components[i].steps_since_meal
            if s >= self.URGENT_FEED or (s >= 1 and budget > reserve):
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawn warriors from idle farmer pairs while wheat allows.
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        while (step <= self.SPAWN_LAST_STEP and len(farmers) >= 3
               and budget >= self.SPAWN_COST + reserve):
            # Keep at least one farmer producing wheat.
            pair = farmers[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            farmers = farmers[2:]
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 3) Everyone else: healthy, fed warriors go to the cave; the rest farm.
        for i in remaining:
            c = components[i]
            if (c.role == "Warrior" and step >= self.LAUNCH_STEP
                    and c.hp >= 1 and c.steps_since_meal < self.URGENT_FEED):
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.RETREAT_AT or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```