## Diagnosis

Two problems remain:

1. **Starvation at `initial_wheat=15`.** Spawning spent wheat that was needed for meals. Steven ran out of food at step 19 because the wheat budget was not checked against the meals due in the next step.
2. **No win within 30 steps.** The cave was often under-staffed, and the spawn logic kept pulling villagers out of it. The Dragon's 40% chance of hitting everyone in the cave also drains HP from the whole group, so the attack needs to be sustained rather than bursty.

Dragon regeneration only applies on steps where nobody attacks, so the real goal is to keep at least one attacker in the cave on every step while the army grows.

## Changes

**Village phase**
- **Feeding comes first and is budgeted.** Villagers with 3 or more steps since eating are always fed when wheat allows. Villagers with 1 or 2 steps are fed when wheat is above a reserve. The reserve is one wheat per villager, so the next step's meals are covered.
- **Spawning uses only leftover wheat.** A warrior spawns from an idle pair (farmers preferred) only if the wheat left after meals covers the 12-wheat cost plus the reserve.
- **One farmer always stays home** to produce wheat, which keeps meals and spawns funded.
- **Launch from step 4.** Every other healthy, recently fed villager goes to the cave, so the Dragon is attacked from the start of the assault.

**Cave phase**
- Attack by default.
- Retreat at 3 steps since eating, so the trip home (one step) and the meal happen before the 6-step starvation limit. Also retreat at 1 HP.

**Caveat:** I have not measured these thresholds in the simulator. The wheat and attack-rate reasoning suggests they are safer for starvation and should give more sustained damage, but the win rate still needs checking.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency; always feed those at >= URGENT_FEED steps,
        feed those at >= 1 step only if wheat is above a reserve.
      - Spawn warriors from idle pairs (farmers preferred) only with leftover wheat
        after meals, keeping a reserve of one wheat per villager.
      - Keep one farmer at home as the wheat supply.
      - From LAUNCH_STEP on, send healthy, recently fed villagers to the cave.
    Cave:
      - Attack by default; retreat at RETREAT_STEPS since meal or at 1 HP.
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 3
    RETREAT_STEPS = 3
    LAUNCH_STEP = 4
    SPAWN_COST = 12
    SPAWN_STEP_LIMIT = 24
    RECENT_MEAL = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}
        reserve = max(1, n)

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, most urgent first.
        budget = wheat
        for i in order:
            s = components[i].steps_since_meal
            if budget < 1:
                break
            if s >= self.URGENT_FEED or (s >= 1 and budget > reserve):
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Keep one farmer at home as the wheat supply.
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        if farmers:
            assignment[farmers[0]] = "farm"
            remaining = [i for i in remaining if i != farmers[0]]

        # 3) Spawn warriors from idle pairs with leftover wheat.
        while (step <= self.SPAWN_STEP_LIMIT and len(remaining) >= 2
               and budget >= self.SPAWN_COST + reserve):
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 4) Launch healthy, recently fed villagers; everyone else farms.
        for i in remaining:
            c = components[i]
            if (step >= self.LAUNCH_STEP and c.hp >= 1
                    and c.steps_since_meal <= self.RECENT_MEAL):
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETREAT_STEPS or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```