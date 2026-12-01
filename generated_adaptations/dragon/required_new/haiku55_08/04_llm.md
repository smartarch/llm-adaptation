## Diagnosis of the failures

- **Wheat overspending:** The previous version fed villagers and spawned without tracking how much wheat each action consumed. Meals and spawns in the same step could together exceed the stock. This caused the "Not enough wheat" errors and the later starvation.
- **Unassigned villagers:** I used `in` and `id()` checks on lists to decide group membership. This is fragile and could leave a villager unassigned. The new version assigns each component exactly once, by index, in a single pass.
- **Dragon never killed:** Warriors returned to the Village too early and cave time was short, so damage per step was low. The new version keeps a stable attacking group and spawns warriors only when the wheat budget can cover meals first.

## Revised strategy

1. **Budget wheat first.** Start with the farm's wheat and subtract the cost of each action as it is assigned. Meals have top priority, since starvation is the only way to lose villagers in a way the spawn logic cannot recover from. Then spawns, then the remaining villagers farm.
2. **Eat in time.** Any villager with `steps_since_meal >= 2` goes to "eat" if wheat allows. Those closest to starving are served first.
3. **Strike in waves.** Healthy warriors that ate recently (`steps_since_meal <= 1`) go to the cave. The Dragon takes 3 damage per warrior-step, and attacks continue until the Dragon dies.
4. **Recall for food.** In the cave, a warrior attacks while `steps_since_meal <= 3` and returns to the Village at 4, so it eats before the 6-step starvation limit.
5. **Spawn warriors.** When wheat remains after meals, two idle farmers are placed in "spawn warrior" to add damage. Spawning requires 12 wheat plus a reserve of 1 for each villager who will need a meal next step.
6. **Assign everyone.** Every component receives exactly one group in each method, so none are left unassigned.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware warrior rotation:
      - Meals are funded first so no villager starves.
      - Warriors that were fed recently strike the Dragon in the Cave.
      - Warriors are spawned only from wheat left after meals.
      - Every component is assigned exactly once per step.
    """

    EAT_THRESHOLD = 2        # village: eat when steps_since_meal >= this
    CAVE_ENTRY_MAX = 1       # enter cave only if fed within this many steps
    CAVE_STAY_MAX = 3        # keep attacking while steps_since_meal <= this
    RETURN_AT = 4            # cave: go home when steps_since_meal >= this
    MIN_HP_FOR_CAVE = 3
    WARRIOR_COST = 12
    FARMER_COST = 10
    MEAL_COST = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _steps(c):
        value = getattr(c, "steps_since_meal", 0)
        return value if value is not None else 0

    @staticmethod
    def _hp(c):
        value = getattr(c, "hp", 0)
        return value if value is not None else 0

    @staticmethod
    def _role(c):
        return getattr(c, "role", "")

    @staticmethod
    def _dragon_alive(environment):
        dragon = getattr(environment, "dragon", None)
        if dragon is None:
            return True
        hp = getattr(dragon, "hp", 1)
        return (hp if hp is not None else 0) > 0

    @staticmethod
    def _wheat(environment):
        farm = getattr(environment, "farm", None)
        if farm is None:
            return 0
        value = getattr(farm, "wheat", 0)
        return value if value is not None else 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        groups = {}  # index -> group name
        budget = self._wheat(environment)
        dragon_alive = self._dragon_alive(environment)

        # 1) Meals first: most starved villagers are served first.
        hungry = [i for i, c in enumerate(comps) if self._steps(c) >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda i: -self._steps(comps[i]))
        for i in hungry:
            if budget >= self.MEAL_COST:
                groups[i] = "eat"
                budget -= self.MEAL_COST
            # If no wheat, the villager cannot eat; we still must assign it.
            # Keep it in farming so it at least produces wheat next step.
            else:
                groups[i] = "farm"

        # 2) Warriors that were fed recently strike the Dragon.
        if dragon_alive:
            for i, c in enumerate(comps):
                if i in groups:
                    continue
                if (self._role(c) == "Warrior"
                        and self._steps(c) <= self.CAVE_ENTRY_MAX
                        and self._hp(c) >= self.MIN_HP_FOR_CAVE):
                    groups[i] = "cave"

        # 3) Spawn a warrior from leftover wheat, using two idle farmers.
        idle_farmers = [i for i, c in enumerate(comps)
                        if i not in groups and self._role(c) == "Farmer"
                        and self._steps(c) < self.EAT_THRESHOLD]
        reserve = sum(1 for i in groups if groups[i] == "eat")  # meals due next step
        if dragon_alive and len(idle_farmers) >= 2 and budget - reserve >= self.WARRIOR_COST:
            for i in idle_farmers[:2]:
                groups[i] = "spawn warrior"
            budget -= self.WARRIOR_COST

        # 4) Everyone else farms.
        for i in range(len(comps)):
            if i not in groups:
                groups[i] = "farm"

        for i, c in enumerate(comps):
            environment.assign_group(c, groups[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) <= self.CAVE_STAY_MAX and self._hp(c) > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```