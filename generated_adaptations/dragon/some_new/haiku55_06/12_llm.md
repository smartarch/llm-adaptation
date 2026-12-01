## Diagnosis

The win rate is still 0%, so the Dragon survives all 30 steps. The last version had three problems:

1. **The army was too small.** Spawn pairs were drawn from the same pool as attackers, so warriors were repeatedly pulled home to spawn and the cave was often empty. The "no warriors" failures show this directly.
2. **Attack gaps let the Dragon regenerate.** Villagers were cycled one or two at a time, so the Dragon was often unattacked and healed 5 HP per step.
3. **Launch was too gated.** Villagers stayed home for several steps even when they were fed and healthy.

## Changes

**Strategy: build the army early, then attack with everyone.**

- **Opening (steps 1 to 5):** Farmers farm and warriors spawn. Spawn pairs are taken from idle villagers, preferring farmers, and several spawns can happen in one step if wheat allows. Wheat accumulates quickly because farmers make 5 wheat per step.
- **Assault (step 6 onward):** All healthy villagers except one wheat-producing farmer go to the cave. Farmers attack too, since each adds 1 damage per step and the Dragon regenerates 5 HP per unattacked step.
- **Feeding:** Villagers are fed once they reach 2 steps since their last meal. Villagers returning from the cave are fed immediately, so they can go back out the next step.
- **Retreat:** Cave villagers leave at 3 steps since eating, or when HP is critical. The trip home is one step, so they still eat before the 6-step limit.
- **Warrior replacement:** Spawning continues through the assault whenever wheat allows and there are two idle villagers. This keeps a warrior count up if the Dragon kills some.

**Caveat:** I have not run the simulator on these numbers. The attack-rate argument (roughly 3 damage per warrior per step against 5 regeneration) suggests this should finish within the 30-step limit, but the thresholds may still need tuning.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers with steps_since_meal >= FEED_THRESHOLD (most urgent first).
      - Spawn warriors early and during the assault whenever wheat allows,
        using idle villagers as the spawn pair (farmers preferred).
      - Launch all healthy villagers to the cave from LAUNCH_STEP on,
        keeping one farmer at home to produce wheat.
    Cave:
      - Attack by default; retreat when steps_since_meal >= RETREAT_STEPS
        or HP is critical.
    Every component is placed into exactly one group per call.
    """

    FEED_THRESHOLD = 2
    RETREAT_STEPS = 3
    LAUNCH_STEP = 6
    SPAWN_COST = 12
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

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
            if budget < 1:
                break
            if components[i].steps_since_meal >= self.FEED_THRESHOLD:
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawning: take idle pairs (farmers first) while wheat allows.
        # Keep a small reserve of one wheat per villager for upcoming meals.
        reserve = math.ceil(n / 3)
        while len(remaining) >= 2 and budget >= self.SPAWN_COST + reserve and step <= 20:
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 3) Keep one farmer at home as the wheat supply.
        farm_worker = None
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        if farmers and (step < self.LAUNCH_STEP or budget < n):
            farm_worker = farmers[0]
            assignment[farm_worker] = "farm"
            remaining = [i for i in remaining if i != farm_worker]

        # 4) Assault: launch everyone else from LAUNCH_STEP on; before that, farm.
        for i in remaining:
            if step >= self.LAUNCH_STEP and components[i].hp >= 1:
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            needs_food = c.steps_since_meal >= self.RETREAT_STEPS
            if c.role == "Warrior":
                too_weak = c.hp <= self.WARRIOR_RETREAT_HP
            else:
                too_weak = c.hp <= self.FARMER_RETREAT_HP

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```