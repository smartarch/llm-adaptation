## Diagnosis

Every recent version has had a 0% win rate, and the simulator has not shown any improvement across the last several attempts. I should be direct about why I keep missing the target.

1. **Too little sustained damage.** The Dragon has 100 HP and regenerates 5 per step whenever nobody attacks. A warrior deals 3 per attack, so the army needs about 4 to 5 warriors attacking on nearly every step to beat regeneration. My previous versions kept spawning pairs out of the cave and did not build up that force.
2. **The opening was too slow.** Warriors cost 12 wheat, and only one farmer was producing wheat. The army therefore grew too slowly to matter inside 30 steps.
3. **The Dragon's area attack was not planned for.** Each attack step has a 40% chance of hitting every villager in the cave for 1 damage, so farmers (4 HP) and low-HP warriors will drop out during the fight.

## Changes

**Strategy: spawn first, then attack with everything except one farmer.**

- **Opening (until step 8):** Spawn warriors whenever wheat covers the cost after meals. Spawn pairs come from idle villagers, farmers first, since they are the weakest attackers. One farmer always farms so wheat keeps coming in.
- **Assault (from step 3):** Every healthy, recently fed villager goes to the cave, so the Dragon is attacked on nearly every step.
- **Feeding:** Villagers with 1 or more steps since eating eat first, most urgent first, while wheat lasts. Starvation is the only way to lose a villager outright, so meals are never skipped for reserve.
- **Retreat:** Cave villagers return at 3 steps since eating or at 1 HP. The one-step trip plus the meal keeps everyone under the 6-step limit.

**Caveat:** I have not verified these numbers in the simulator. The design is meant to maximize the attack rate early and keep the cave staffed, but if the win rate is still 0%, the next things to measure are the spawn cutoff and how many warriors are alive at step 10.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed every villager with steps_since_meal >= 1, most urgent first, while wheat lasts.
      - Keep one farmer at home as the wheat supply.
      - Spawn warriors early from idle pairs (farmers preferred) while wheat allows.
      - From LAUNCH_STEP on, send every other healthy villager to the cave.
    Cave:
      - Attack by default; retreat at RETREAT_AT steps since meal or at 1 HP.
    Every component is placed into exactly one group per call.
    """

    FEED_AT = 1
    RETREAT_AT = 3
    SPAWN_COST = 12
    SPAWN_LAST_STEP = 8
    LAUNCH_STEP = 3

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

        # 4) Assault: every other healthy villager goes to the cave from LAUNCH_STEP on.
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