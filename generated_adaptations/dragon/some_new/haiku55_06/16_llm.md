## Diagnosis

The win rate is still 0%, so the Dragon survives all 30 steps. The remaining failures have two causes:

1. **The attack was not sustained.** Villagers were pulled out for spawning and farming, so some steps had no attacker. The Dragon regenerates 5 HP on every such step, which cancels much of the damage.
2. **Spawning and launching competed for the same villagers.** Earlier versions spent the attack force on spawn pairs and held healthy villagers home, so the army stayed small.

The starvation rule is already handled by the cave retreat at 3 steps since eating, and the one-step trip home still leaves a margin before the 6-step limit.

## Changes

**Strategy:** Feed first, keep one farmer home for wheat, spawn warriors only in the early game, and send everyone else to the cave as early as possible.

**Village phase**
- Every villager with `steps_since_meal >= 1` eats, most urgent first, while wheat lasts. Eating is no longer gated by a reserve, because a missed meal is the only way to lose a villager to starvation.
- One farmer always stays on the farm, so wheat keeps coming in.
- Warriors spawn from idle pairs (farmers preferred) through step 15, as long as the remaining wheat covers the cost.
- All other villagers go to the cave from step 2 on.

**Cave phase**
- Attack by default.
- Retreat at 3 steps since eating, or at 1 HP.

**Caveat:** I have not run the simulator on these values. The design is simpler and attacks more consistently, but if the win rate is still 0%, the next things to check are the spawn cutoff step and whether the cave is staffed on every step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed every villager with steps_since_meal >= 1 (most urgent first, wheat permitting).
      - Keep one farmer at home as the wheat supply.
      - Spawn warriors from idle pairs (farmers preferred) through SPAWN_LAST_STEP,
        while leftover wheat covers the cost.
      - Send all other villagers to the cave from LAUNCH_STEP on.
    Cave:
      - Attack by default; retreat at RETREAT_AT steps since meal or at 1 HP.
    Every component is placed into exactly one group per call.
    """

    FEED_AT = 1
    RETREAT_AT = 3
    SPAWN_COST = 12
    SPAWN_LAST_STEP = 15
    LAUNCH_STEP = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding: most urgent first, limited by wheat.
        budget = wheat
        for i in order:
            if budget >= 1 and components[i].steps_since_meal >= self.FEED_AT:
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Keep one farmer at home as the wheat supply.
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        if farmers:
            assignment[farmers[0]] = "farm"
            remaining = [i for i in remaining if i != farmers[0]]

        # 3) Spawn warriors early from idle pairs, farmers preferred.
        if step <= self.SPAWN_LAST_STEP:
            while len(remaining) >= 2 and budget >= self.SPAWN_COST:
                pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
                pair = pool[:2]
                for i in pair:
                    assignment[i] = "spawn warrior"
                remaining = [i for i in remaining if i not in pair]
                budget -= self.SPAWN_COST

        # 4) Everyone else attacks from LAUNCH_STEP on; before that, farm.
        for i in remaining:
            if step >= self.LAUNCH_STEP and components[i].hp >= 1:
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETREAT_AT or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```