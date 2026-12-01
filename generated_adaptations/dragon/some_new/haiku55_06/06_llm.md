## Diagnosis

The remaining failures are all `test_no_required_constraints_violated_at_the_end`, meaning the Dragon was not killed within 30 steps. The win rate fell to 33% because the strategy is too slow:

1. **Launch is too late.** Warriors wait for three warriors or step 12. Each step spent farming delays the damage race.
2. **The attack force is too small.** Only warriors attack, and farmers, which are the majority of the starting population, sit at home. Their 1 damage per attack is still useful in a 30-step limit.
3. **Villagers who just ate are not reused.** After a meal, a villager returns to farming for several steps before going back to the cave. This wastes attack capacity.
4. **Warriors leave the cave too early.** The retreat threshold sends them home at 3 steps since eating, which is necessary for survival, but nothing replaces them in the cave, so the Dragon regenerates.

## Changes

**Timeline:** The Dragon has 100 HP and deals 3 damage per warrior attack, so the fight needs roughly 30 attack-steps in total. The plan is to spend the first few steps building warriors, launch early, and keep the Dragon under constant attack.

**Village phase**
- **Feeding is still priority one**, ordered by urgency and limited to available wheat.
- **Spawning** continues to create warriors (12 wheat, pair in the spawn group) while the step is early (before step 16), keeping a small wheat reserve for meals.
- **Launch is earlier:** warriors go to the cave from step 4 onward if healthy and fed, and farmers join from step 10 onward. A fed villager at home is recycled straight back to the cave, not left farming.
- **A minimum home guard** of one villager stays in the village so there is always someone to farm and to eat in case of cave losses.

**Cave phase**
- Villagers keep attacking unless they are starving (3 or more steps since eating) or too weak to survive another hit. Their retreat counts as one step, so they still reach the village before the 6-step limit.

**Expected effect:** more attack-steps earlier, which reduces dragon regeneration and the chance of hitting the 30-step limit. Survival is still protected by the feeding and retreat rules.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency, never exceeding available wheat.
      - Spawn one warrior per step (pair in spawn group) while early and affordable.
      - Launch fed, healthy warriors early; farmers join later to add damage.
      - Keep one villager at home as a guard/farmer.
    Cave:
      - Attack with everyone healthy and fed; retreat starving or weak villagers.
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 4          # must eat now if wheat allows
    SOFT_FEED = 2            # eat if wheat is above reserve
    RETREAT_STEPS = 3        # leave cave at this many steps since meal
    SPAWN_STEP_LIMIT = 16
    WARRIOR_LAUNCH_STEP = 4
    FARMER_LAUNCH_STEP = 10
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
        reserve = self._reserve(n)

        # 1) Feeding, limited by wheat.
        for i in order:
            s = components[i].steps_since_meal
            if wheat < 1:
                break
            if s >= self.URGENT_FEED or (s >= self.SOFT_FEED and wheat > reserve):
                assignment[i] = "eat"
                wheat -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawn one warrior per step while early and affordable.
        if step < self.SPAWN_STEP_LIMIT and len(remaining) >= 2 and wheat >= 12 + reserve:
            farmers = [i for i in remaining if components[i].role == "Farmer"]
            warriors = [i for i in remaining if components[i].role == "Warrior"]
            pair = (farmers + warriors)[:2]
            if len(pair) == 2:
                for i in pair:
                    assignment[i] = "spawn warrior"
                remaining = [i for i in remaining if i not in pair]
                wheat -= 12

        # 3) Launch fed, healthy villagers; keep one guard at home.
        candidates = []
        for i in remaining:
            c = components[i]
            if c.steps_since_meal >= self.SOFT_FEED:
                continue
            if c.role == "Warrior" and step >= self.WARRIOR_LAUNCH_STEP and c.hp >= self.WARRIOR_MIN_HP:
                candidates.append(i)
            elif c.role == "Farmer" and step >= self.FARMER_LAUNCH_STEP and c.hp >= self.FARMER_MIN_HP:
                candidates.append(i)

        # Keep at least one villager in the village.
        max_away = max(0, len(remaining) - 1)
        candidates.sort(key=lambda i: 0 if components[i].role == "Warrior" else 1)
        go_cave = set(candidates[:max_away])

        for i in remaining:
            assignment[i] = "cave" if i in go_cave else "farm"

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

    @staticmethod
    def _reserve(n_village: int) -> int:
        return max(1, math.ceil(n_village / 3))
```