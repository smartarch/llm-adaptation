## Diagnosis

The win rate dropped to 0% because the dragon never died within 30 steps. Three problems combined:

1. **The damage output never beat the regeneration.** After the first attack, the dragon regenerates 5 HP per step with no attacker. Two warriors deal 6 damage per step, so the net progress is about 1 HP per step. The army has to reach roughly 9 or more damage per step before the fight makes real progress.
2. **Too many villagers stayed home.** The previous version kept a guard, delayed farmers until step 10, and held back warriors. The attack force was never large enough to beat the regeneration.
3. **Launch gates were too conservative.** Waiting for step 4 or step 10 wasted attack-steps, and every wasted step lets the dragon heal.

## Changes

**Strategy:** Launch almost the whole village into the cave as soon as villagers are fed, and keep the dragon under constant attack. Keep one farmer at home to produce wheat, since a farmer makes 5 wheat per step and meals only cost 1 each. Spawn warriors early to grow the damage output.

**Village phase**
- **Feed first:** any villager with `steps_since_meal >= 2` eats, most urgent first, as long as wheat lasts.
- **One farmer farms** as the wheat supply. Its output covers meals and spawning.
- **Spawn warriors** through steps 16 or earlier, using two idle, fed villagers, when wheat covers the 12 cost plus a small reserve.
- **Everyone else launches** to the cave, provided they are healthy. Villagers who are too weak stay home.

**Cave phase**
- Attack by default.
- Retreat at `steps_since_meal >= 3` or when HP is critically low. The return trip, eating, and the next trip out keep every villager within the 6-step starvation limit. The staggered meal times also keep the cave staffed, so the dragon is attacked most steps and cannot regenerate much.

**Known limits:** the optional spawn-pair hint is only partly addressed, and the tuning values were chosen by reasoning about the damage math rather than by measuring them in the simulator. If the win rate stays low, the next thing to tune is the spawn step cutoff and the retreat threshold.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers with steps_since_meal >= 2 (most urgent first, wheat permitting).
      - Keep one farmer at home as the wheat supply.
      - Spawn warriors early using two idle, fed villagers when wheat allows.
      - Launch all other healthy, fed villagers to the cave.
    Cave:
      - Attack by default; retreat starving or critically weak villagers.
    Every component is placed into exactly one group per call.
    """

    FEED_THRESHOLD = 2        # eat when steps_since_meal >= 2
    RETREAT_STEPS = 3         # leave cave at this many steps since meal
    SPAWN_STEP_LIMIT = 16     # spawn only in early game
    SPAWN_RESERVE = 2         # wheat kept after spawning
    WARRIOR_MIN_HP = 3
    FARMER_MIN_HP = 2
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, most urgent first, limited by wheat.
        for i in order:
            if wheat < 1:
                break
            if components[i].steps_since_meal >= self.FEED_THRESHOLD:
                assignment[i] = "eat"
                wheat -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Keep one farmer at home as the wheat supply.
        farmers_rem = [i for i in remaining if components[i].role == "Farmer"]
        farm_worker = farmers_rem[0] if farmers_rem else None
        if farm_worker is not None:
            assignment[farm_worker] = "farm"
            remaining = [i for i in remaining if i != farm_worker]

        # 3) Spawn warriors early using two idle villagers, if affordable.
        if step < self.SPAWN_STEP_LIMIT and len(remaining) >= 2 and wheat >= 12 + self.SPAWN_RESERVE:
            # Prefer farmers as the spawn pair; warriors are better attackers.
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            wheat -= 12

        # 4) Launch healthy villagers to the cave; weak ones stay home.
        for i in remaining:
            c = components[i]
            min_hp = self.WARRIOR_MIN_HP if c.role == "Warrior" else self.FARMER_MIN_HP
            if c.hp >= min_hp:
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