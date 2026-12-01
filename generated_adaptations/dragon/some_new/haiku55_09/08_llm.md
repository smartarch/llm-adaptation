## Diagnosis

The starvation failures come from the cave logic, not the village logic.

- **Cave exits came too late.** Warriors were only forced out at `steps_since_meal >= 5`, and the "keep one attacker" rule could keep a warrior at 4 or more steps. The test treats 4 steps in the Cave as already too late, because the walk back takes one step and the villager then needs to eat before reaching 6.
- **Cave entries were too stale.** Warriors were sent to the Cave with any meal counter below 3. A warrior that entered at counter 2 had only one safe step there.
- **Village eating was slightly loose.** Eating at counter 3 left no margin for a warrior arriving from the Cave.

## Revised strategy

1. **Hard cave exit at 3 steps without food.** Any warrior with `steps_since_meal >= 3`, or `hp <= 1`, leaves the Cave. No "keep one attacker" exception, because the starvation constraint is a hard requirement.
2. **Fresh warriors only enter the Cave.** A warrior goes to the Cave only with `steps_since_meal <= 1`. This gives it two or more safe steps of combat before it must return.
3. **Earlier eating in the Village.** Villagers eat at `steps_since_meal >= 2`. Anyone who arrives from the Cave is then eaten on arrival, with a margin of several steps.
4. **Wheat still converts into warriors.** Meals are funded first, then the remaining wheat (minus a one-wheat reserve) pays for warrior spawns from free farmer pairs.
5. **Farmers stay on the farm** and only go to the Village group when they are in the Cave.

The trade-off is that the Dragon may regenerate during brief gaps. This is acceptable because starvation is an immediate loss condition for the villager, while the Dragon's regeneration is slow relative to the warrior damage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Keep warriors attacking while guaranteeing that no villager ever goes
    too long without food. Warriors enter the Cave only when freshly fed and
    leave as soon as their meal counter reaches the safety limit. Spare wheat
    is converted into warriors from free farmer pairs.
    """

    VILLAGE_EAT_THRESHOLD = 2   # village: eat once this many steps have passed without a meal
    CAVE_ENTRY_MAX = 1          # village: only fresh warriors (counter <= this) go to the cave
    CAVE_LEAVE_THRESHOLD = 3    # cave: must leave for food at this counter (hard starvation limit)
    RETREAT_HP = 1              # warriors at or below this HP go home
    WARRIOR_COST = 12
    MEAL_RESERVE = 1            # wheat kept aside beyond this step's meals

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

        # 2) Spend remaining wheat (keeping a small reserve) on warriors.
        #    Spawn-group members are not consumed, so farmer pairs can be reused.
        spawn_members = []
        while budget - self.MEAL_RESERVE >= self.WARRIOR_COST and len(free_farmers) >= 2:
            spawn_members.append(free_farmers.pop())
            spawn_members.append(free_farmers.pop())
            budget -= self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Freshly fed, healthy warriors go to the Cave to attack.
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