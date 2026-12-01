## Diagnosis

The 0% win rate and the failing hint tests have one clear cause: **spawning often fails to find a pair of farmers.** Hungry farmers are removed from the candidate pool when they are sent to eat, and the old code only ever considered one pair per step. When two farmers were fed, no pair was left, so spawning stopped even with enough wheat (the step-5 case with 16 wheat).

The fix has three parts:

1. **Spawn from all available non-hungry farmers.** The code now builds the pool after feeding and spawns as many pairs as wheat, the reserve, and the targets allow in a single step.
2. **Track spawns within the step.** The reserve and the farmer and warrior targets count villagers spawned earlier in the same step, so the code does not overspend.
3. **Keep the proven parameters.** Three farmers for the economy, up to 20 warriors, the same feeding order, and the same cave rules (return at 3 steps without a meal or below 3 HP). These keep the 6-step starvation limit with a margin.

## Revised strategy

- **Village:** feed the most-starved villagers first. Then, from the remaining non-hungry farmers, form as many pairs as allowed. Each pair spawns a farmer while the farmer target is unmet, otherwise a warrior, always keeping one meal of reserve per villager. Healthy, fed warriors go to the cave. Everyone else farms.
- **Cave:** warriors attack unless they are hungry or below 3 HP, in which case they return to the village. Farmers never enter the cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-warriors strategy:
      - Feed the most-starved villagers first (threshold 2 in the village).
      - From the remaining non-hungry farmers, form as many pairs as wheat allows:
        farmer pairs until 3 farmers exist, then warrior pairs up to 20 warriors.
        Spawns within a step count toward the targets and the wheat reserve.
      - Keep one meal of wheat in reserve per villager when spawning.
      - Healthy, fed warriors attack in the Cave; they return to eat after 3 steps
        without a meal or when badly wounded.
      - Farmers never fight; they farm.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= 2
    CAVE_EXIT_THRESHOLD = 3    # cave: return to village when steps_since_meal >= 3
    MIN_HP_TO_ATTACK = 3       # warriors with < 3 HP retreat
    FARMER_COST = 10
    WARRIOR_COST = 12
    TARGET_FARMERS = 3
    TARGET_WARRIORS = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        total_villagers = n_farmers + n_warriors

        assigned = set()

        # 1) Feed the most-starved villagers first (each meal consumes 1 wheat)
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        for c in hungry:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # 2) Spawn as many pairs as allowed, from non-hungry farmers
        rest = [c for c in components if id(c) not in assigned]
        farmer_pool = [c for c in rest if c.role == "Farmer"]

        spawned_farmers = 0
        spawned_warriors = 0
        i = 0
        while len(farmer_pool) - i >= 2:
            reserve = total_villagers + spawned_farmers + spawned_warriors
            if (n_farmers + spawned_farmers) < self.TARGET_FARMERS and \
                    budget >= self.FARMER_COST + reserve:
                group = "spawn farmer"
                budget -= self.FARMER_COST
                spawned_farmers += 1
            elif (n_warriors + spawned_warriors) < self.TARGET_WARRIORS and \
                    budget >= self.WARRIOR_COST + reserve:
                group = "spawn warrior"
                budget -= self.WARRIOR_COST
                spawned_warriors += 1
            else:
                break

            for c in farmer_pool[i:i + 2]:
                environment.assign_group(c, group)
                assigned.add(id(c))
            i += 2

        # 3) Remaining villagers: fed, healthy warriors go to the cave; others farm
        for c in rest:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_ATTACK:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role != "Warrior":
                environment.assign_group(c, "village")
                continue

            needs_food = c.steps_since_meal >= self.CAVE_EXIT_THRESHOLD
            too_weak = c.hp < self.MIN_HP_TO_ATTACK

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```