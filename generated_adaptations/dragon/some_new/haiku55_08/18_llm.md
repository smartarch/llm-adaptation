## Diagnosis

The same two end-of-game tests still fail: seed=3 and no_initial_warriors. The Dragon survives 30 steps in those runs, and the simulation win rate is still 67%. The previous change only raised the warrior cap, which did not help. The cap is not the bottleneck in these runs.

The likely bottleneck is the third farmer. It costs 10 wheat and uses a farmer pair that could otherwise spawn a warrior. In the runs that fail, that delay leaves the attack force too small for too long. Two farmers produce 10 wheat per step, which is enough to pay for feeding and warrior spawns at this army size. The earlier 0% result came from a pairing bug, which the current spawn loop already fixes.

## Change

- **Economy:** `TARGET_FARMERS` goes from 3 to 2, so more pairs go to warriors early.
- **Warrior cap:** kept at 24.
- **Feeding, reserve, and cave rules:** unchanged. Feeding is still first, the reserve is still one meal per villager, and warriors still return after 3 steps without a meal or below 3 HP. This keeps the 6-step starvation limit and the optional hint tests intact.

I have not run the test suite or the simulator on this version. The change is a tuning guess based on the economy arithmetic, so the two required failures may remain. If they do, the next levers are the feeding threshold and the cave-exit threshold.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-light, warrior-heavy strategy:
      - Feed the most-starved villagers first (threshold 2 in the village).
      - From the remaining non-hungry farmers, form as many pairs as wheat allows:
        farmer pairs until 2 farmers exist, then warrior pairs up to 24 warriors.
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
    TARGET_FARMERS = 2
    TARGET_WARRIORS = 24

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