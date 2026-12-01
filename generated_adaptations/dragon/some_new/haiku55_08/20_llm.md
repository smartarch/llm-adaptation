## Diagnosis

The 0% win rate points to an economy collapse, not a tuning problem. My last change lowered the farmer target to 2, but the spawn loop can take every farmer out of the field. Two farmers in a spawn group produce no wheat that step. If warriors are spawned on most steps, wheat income falls to zero and the army starves.

The hint failure at step 5 has the same cause. Feeding reduces the budget first, and the reserve check (`cost + total villagers`) then rejects the spawn.

Two facts about the rules shape the fix:
- A spawn group does not consume the villagers. They only need to be assigned to the group on the step of the spawn.
- A pair that is spawning does not farm that step.

## Fix

1. **Keep at least one farmer farming** whenever the economy is established. A warrior pair may use farmers only while at least three non-hungry farmers are available, so one stays on the farm.
2. **Allow economy-building spawns with two farmers.** Until the farmer target is met, a pair may take every farmer, but only once, because the farmer target is then reached.
3. **Restrict warrior spawns from a two-farmer pool** to every other step. This caps the income loss at half the steps.
4. **Keep the feeding, reserve, and cave rules** unchanged, so the starvation limit and the cave-exit margin still hold.

I have not run the tests or the simulator on this version. The thresholds are estimates from the economy arithmetic, so the required tests may still fail. If they do, the next levers are the farmer target and the alternation rule.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-protected, warrior-heavy strategy:
      - Feed the most-starved villagers first (threshold 2 in the village).
      - Build a small farmer economy first (target 3 farmers).
      - Warrior spawns never take the last farmer off the farm, except when
        the economy is still being built. With only two farmers, warrior spawns
        happen on every other step only, so wheat income never fully stops.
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

        # 2) Spawn pairs from non-hungry farmers
        rest = [c for c in components if id(c) not in assigned]
        farmer_pool = [c for c in rest if c.role == "Farmer"]

        spawned_farmers = 0
        spawned_warriors = 0
        i = 0
        while len(farmer_pool) - i >= 2:
            remaining = len(farmer_pool) - i
            reserve = total_villagers + spawned_farmers + spawned_warriors
            farmers_total = n_farmers + spawned_farmers

            if farmers_total < self.TARGET_FARMERS and budget >= self.FARMER_COST + reserve:
                # Economy building: a pair may take the farm briefly.
                group = "spawn farmer"
                budget -= self.FARMER_COST
                spawned_farmers += 1
            elif (n_warriors + spawned_warriors) < self.TARGET_WARRIORS \
                    and budget >= self.WARRIOR_COST + reserve:
                # Warrior spawn: keep at least one farmer farming when possible.
                if remaining >= 3:
                    ok = True
                else:
                    # Only two farmers left: spawn on alternating steps only.
                    ok = (step % 2 == 0)
                if not ok:
                    break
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