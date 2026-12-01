## Diagnosis

The starvation rules are now satisfied, but the Dragon survives 30 steps. The cause is throughput, not safety:

- **Attack duty cycle is low.** A warrior attacks for about two steps, then walks home and eats, so each cohort is in the Cave only about half the time. Gaps let the Dragon regenerate 5 HP per step.
- **Army growth is slow.** Warriors are spawned only when wheat exceeds 12 plus a one-wheat reserve. Meals can drain that reserve as the group grows, so the army stays small.
- **Wasted spawn budget.** The spawn pass uses only the current budget and ignores how many villagers will need meals next step.

## Revised strategy

1. **Keep the starvation rules unchanged.** Villagers eat in the Village at `steps_since_meal >= 2`. Warriors leave the Cave at `steps_since_meal >= 3` or `hp <= 1`. Warriors enter the Cave only when fresh (`steps_since_meal <= 1`).
2. **Reserve wheat for upcoming meals.** Before spawning, the village pass reserves one wheat per villager, since everyone may need a meal soon. Spending the rest on warriors makes the army grow faster without risking starvation.
3. **Spawn from free farmers only.** Farmers already scheduled to eat are excluded, so meals are never delayed by spawning.
4. **Full cave staffing.** Every fresh warrior is sent to the Cave. The Cave staffing count is read from `environment.warriors`, so the strategy always knows how many attackers are active and does not hold back damage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximize sustained damage on the Dragon while respecting the hard
    starvation limit. Wheat is spent on new warriors only after reserving
    enough for every villager's next meal, and every fresh, healthy warrior
    is sent to attack so the Dragon has little time to regenerate.
    """

    VILLAGE_EAT_THRESHOLD = 2   # village: eat once this many steps have passed without a meal
    CAVE_ENTRY_MAX = 1          # village: only fresh warriors (counter <= this) enter the cave
    CAVE_LEAVE_THRESHOLD = 3    # cave: leave for food at this counter (hard starvation limit)
    RETREAT_HP = 1              # warriors at or below this HP go home
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = max(0, environment.farm.wheat)

        hungry, free_farmers, ready_warriors, others = [], [], [], []
        for c in components:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD:
                hungry.append(c)
            elif c.role == "Farmer":
                free_farmers.append(c)
            elif (c.role == "Warrior" and c.hp > self.RETREAT_HP
                  and c.steps_since_meal <= self.CAVE_ENTRY_MAX):
                ready_warriors.append(c)
            else:
                others.append(c)

        # 1) Feed the hungry first. Starvation cannot be recovered from.
        for c in hungry:
            if budget > 0:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Reserve one wheat per villager for next step's meals, then spend
        #    the surplus on warriors. Spawn-group members are not consumed.
        reserve = len(components)
        spawn_members = []
        while budget - reserve >= self.WARRIOR_COST and len(free_farmers) >= 2:
            spawn_members.append(free_farmers.pop())
            spawn_members.append(free_farmers.pop())
            budget -= self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Every fresh, healthy warrior attacks. Cave staffing is read from
        #    environment.warriors so the Dragon keeps taking damage.
        for c in ready_warriors:
            environment.assign_group(c, "cave")

        # 4) Everyone else works the farm.
        for c in free_farmers:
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