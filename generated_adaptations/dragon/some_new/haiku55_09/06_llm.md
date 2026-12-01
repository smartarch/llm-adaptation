## Diagnosis

The required-at-end test fails because the Dragon survives 30 steps. The previous version had two throughput problems:

- **Warriors left the Cave too often.** They left at `steps_since_meal >= 3`, which emptied the Cave in waves. Whenever nobody attacked, the Dragon regenerated 5 HP.
- **Spawning was too slow.** Spawn pairs were limited by the number of free farmers who were fed and not hungry. Wheat piled up unused, so the army stayed small.

## Revised strategy

1. **Maximize attackers early.** Spawning does not consume the spawn group, so every pair of free farmers can make a warrior whenever wheat allows. The village pass keeps a small meal reserve and spends everything else on as many warriors as the free farmers permit. Damage scales with warrior count, and the Dragon has 100 HP, so this is the fastest route to a win.
2. **Never leave the Cave empty.** Warriors leave for food at `steps_since_meal >= 4`. If that would empty the Cave, the warrior with the lowest meal counter stays, as long as it is not at its starvation limit. This prevents the Dragon from regenerating.
3. **Forced exits.** A warrior is always sent out when its meal counter reaches 5, or when its HP is 1, so it cannot starve or die in the Cave.
4. **Farmers stay on the farm.** They deal only 1 damage and have only 4 HP, so their wheat is worth more than their damage.
5. **Eating threshold of 3 in the Village.** This still stays below the 6-step starvation limit, and it saves wheat compared with eating every step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximize sustained damage: convert spare wheat into warriors as quickly as
    free farmer pairs allow, keep at least one warrior attacking in the Cave at
    all times so the Dragon never regenerates, and rotate warriors out for food
    before they can starve.
    """

    EAT_THRESHOLD = 3          # village: eat once this many steps have passed without a meal
    CAVE_LEAVE_THRESHOLD = 4   # cave: leave for food at this many steps without a meal
    FORCED_LEAVE = 5           # cave: must leave at this point regardless of the Dragon
    RETREAT_HP = 1             # warriors at or below this HP go home
    WARRIOR_COST = 12
    MEAL_RESERVE = 1           # wheat kept aside beyond the meals eaten this step

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = max(0, environment.farm.wheat)

        hungry, free_farmers, ready_warriors, others = [], [], [], []
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                hungry.append(c)
            elif c.role == "Farmer":
                free_farmers.append(c)
            elif c.role == "Warrior" and c.hp > self.RETREAT_HP:
                ready_warriors.append(c)
            else:
                others.append(c)

        # 1) Feed the hungry first. Starvation is the one thing that cannot be recovered from.
        for c in hungry:
            if budget > 0:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Spend remaining wheat (keeping a small reserve) on warriors from farmer pairs.
        #    Spawn-group members are not consumed, so each pair can be reused every step.
        spawn_members = []
        while budget - self.MEAL_RESERVE >= self.WARRIOR_COST and len(free_farmers) >= 2:
            spawn_members.append(free_farmers.pop())
            spawn_members.append(free_farmers.pop())
            budget -= self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Fed, healthy warriors head to the Cave to attack.
        for c in ready_warriors:
            environment.assign_group(c, "cave")

        # 4) Everyone else works the farm (wheat income for meals and spawns).
        for c in free_farmers:
            environment.assign_group(c, "farm")
        for c in others:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role != "Warrior"]

        # Farmers never fight in the Cave; send them home to farm.
        for c in farmers:
            environment.assign_group(c, "village")

        # Decide who must leave now.
        must_leave, may_leave, stay = [], [], []
        for c in warriors:
            if c.hp <= self.RETREAT_HP or c.steps_since_meal >= self.FORCED_LEAVE:
                must_leave.append(c)
            elif c.steps_since_meal >= self.CAVE_LEAVE_THRESHOLD:
                may_leave.append(c)
            else:
                stay.append(c)

        # Keep the Dragon under pressure: if nobody would remain attacking,
        # keep the warrior with the most food/HP margin among the "may leave" group.
        if not stay and may_leave:
            may_leave.sort(key=lambda c: (c.steps_since_meal, -c.hp))
            stay.append(may_leave.pop(0))

        for c in must_leave + may_leave:
            environment.assign_group(c, "village")
        for c in stay:
            environment.assign_group(c, "attack")
```