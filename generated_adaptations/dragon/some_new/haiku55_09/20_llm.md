## Diagnosis

Two tests still fail, both on the 30-step deadline (seed=3 and the no-initial-warriors start). Starvation and assignment checks pass. The remaining problem is damage throughput. The Dragon has 100 HP, and the army grows too slowly to finish before the step limit.

The previous version had two bottlenecks:

- **Spawning used only pairs, one spawn per pair per step.** With only a few free farmers, the army grew by at most one or two warriors per step, and early wheat sat idle.
- **The spawn budget was reduced by a reserve based on the next step's meals**, which delayed spawns when wheat was tight.

## Revised strategy

1. **Spawn as many warriors as the farmers and wheat allow, every step.** All free farmers are placed in the "spawn warrior" group in pairs, and the number of pairs is limited only by wheat minus the meals due this step. Spawned warriors are fed, so they can enter the Cave on the next step.
2. **Meals due this step are funded first.** Warriors and farmers still get fed on time. The reserve for next step's meals is kept at a small fixed amount instead of a count of villagers, so it no longer blocks spawning.
3. **Keep the starvation limits unchanged.** Farmers eat at counter 4, warriors at counter 2 in the Village. Fresh warriors (counter at most 1) enter the Cave. Warriors leave at counter 3 or at HP 1.
4. **Cave rule.** Warriors that are safe to stay attack. Warriors that must leave go home.

I have not run this against the test suite or the simulator. The change most likely to matter is the spawn rule, so that is the first thing to check if the deadline still fails.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximize early damage by converting nearly all spare wheat into warriors,
    as many as free farmer pairs allow each step. Warriors rotate through the
    Cave under the starvation limits so the Dragon rarely gets to regenerate.
    """

    FARMER_EAT_THRESHOLD = 4    # farmers stay in the village and can eat less often
    WARRIOR_EAT_THRESHOLD = 2   # warriors eat as soon as they are back home
    CAVE_ENTRY_MAX = 1          # only fresh warriors (counter <= this) enter the cave
    CAVE_LEAVE_THRESHOLD = 3    # hard starvation limit for warriors in the cave
    RETREAT_HP = 1              # warriors at or below this HP go home
    WARRIOR_COST = 12
    NEXT_STEP_RESERVE = 1       # small buffer kept for emergencies

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _eat_threshold(self, c):
        return self.FARMER_EAT_THRESHOLD if c.role == "Farmer" else self.WARRIOR_EAT_THRESHOLD

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = max(0, environment.farm.wheat)

        hungry, free_farmers, fresh_warriors, others = [], [], [], []
        for c in components:
            if c.steps_since_meal >= self._eat_threshold(c):
                hungry.append(c)
            elif c.role == "Farmer":
                free_farmers.append(c)
            elif (c.role == "Warrior" and c.hp > self.RETREAT_HP
                  and c.steps_since_meal <= self.CAVE_ENTRY_MAX):
                fresh_warriors.append(c)
            else:
                others.append(c)

        # 1) Feed the hungry first. Starvation cannot be recovered from.
        for c in hungry:
            if budget > 0:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Spawn as many warriors as possible. Each pair of farmers in the
        #    spawn group yields one warrior for 12 wheat. Keep a small buffer.
        max_pairs = len(free_farmers) // 2
        affordable = max(0, (budget - self.NEXT_STEP_RESERVE) // self.WARRIOR_COST)
        pairs = min(max_pairs, affordable)

        spawn_members = free_farmers[:2 * pairs]
        remaining_farmers = free_farmers[2 * pairs:]
        budget -= pairs * self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Fed, healthy warriors attack in the Cave.
        for c in fresh_warriors:
            environment.assign_group(c, "cave")

        # 4) Remaining farmers and any other villagers work the farm.
        for c in remaining_farmers:
            environment.assign_group(c, "farm")
        for c in others:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Farmers never fight; send them home.
            if c.role != "Warrior":
                environment.assign_group(c, "village")
                continue

            # Hard rules: leave before starvation or death.
            if c.hp <= self.RETREAT_HP or c.steps_since_meal >= self.CAVE_LEAVE_THRESHOLD:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```