## Diagnosis

The remaining failures are all "Dragon must be killed within 30 steps." Every starvation and wheat-budget constraint now passes. The bottleneck is damage output: too few warriors are in the Cave at once, and each one spends a large share of its time walking or eating.

## Changes

1. **Larger strike group.** Warriors enter the Cave when they have eaten in the last 2 steps (previously 1) and have at least 2 HP (previously 3). This gives more attack-steps per cycle. Starvation is still safe because cave villagers return at `steps_since_meal >= 4`.
2. **Farmers join the attack when the Dragon is nearly dead.** Farmers deal 1 damage, so they only help in the final stretch. When the Dragon has 12 HP or less, fed farmers with at least 3 HP also strike. This finishes the fight sooner without risking the farm early on.
3. **Spawn budget unchanged.** The reserve logic from the last version is kept, so no villager starves.

These changes add damage and shorten the fight. They don't guarantee a win within 30 steps, since the Dragon's random attacks can still kill villagers, but they improve the odds.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware aggressive warrior rotation:
      - Meals are funded first so no villager starves.
      - Wheat is reserved for villagers who will need a meal soon,
        including villagers currently in the Cave.
      - Warriors fed in the last 2 steps strike the Dragon.
      - Farmers join the strike only when the Dragon is nearly dead.
      - Warriors are spawned from surplus wheat.
      - Every component is assigned exactly once per step.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    RESERVE_THRESHOLD = 3      # will need food next step if steps >= this
    CAVE_ENTRY_MAX = 2         # enter cave if fed within this many steps
    CAVE_STAY_MAX = 3          # keep attacking while steps_since_meal <= this
    MIN_HP_FOR_CAVE = 2
    FINISH_HP = 12             # farmers join the attack when Dragon hp <= this
    MIN_HP_FARMER_FINISH = 3
    WARRIOR_COST = 12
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
    def _location(c):
        return getattr(c, "location", "")

    @staticmethod
    def _dragon_hp(environment):
        dragon = getattr(environment, "dragon", None)
        if dragon is None:
            return 100
        hp = getattr(dragon, "hp", 100)
        return hp if hp is not None else 0

    @staticmethod
    def _wheat(environment):
        farm = getattr(environment, "farm", None)
        if farm is None:
            return 0
        value = getattr(farm, "wheat", 0)
        return value if value is not None else 0

    def _cave_villagers_needing_food(self, environment):
        """Cave villagers that will need a meal soon after returning."""
        count = 0
        for attr in ("warriors", "farmers"):
            for v in (getattr(environment, attr, None) or []):
                if self._location(v) == "Cave" and self._steps(v) >= self.RESERVE_THRESHOLD:
                    count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        groups = {}
        budget = self._wheat(environment)
        dragon_hp = self._dragon_hp(environment)
        dragon_alive = dragon_hp > 0

        # 1) Meals first, most starved villagers served first.
        hungry = [i for i, c in enumerate(comps) if self._steps(c) >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda i: -self._steps(comps[i]))
        for i in hungry:
            if budget >= self.MEAL_COST:
                groups[i] = "eat"
                budget -= self.MEAL_COST
            else:
                groups[i] = "farm"

        # 2) Strike group: fed warriors, plus fed farmers when the Dragon is nearly dead.
        if dragon_alive:
            for i, c in enumerate(comps):
                if i in groups:
                    continue
                if (self._role(c) == "Warrior"
                        and self._steps(c) <= self.CAVE_ENTRY_MAX
                        and self._hp(c) >= self.MIN_HP_FOR_CAVE):
                    groups[i] = "cave"
                elif (dragon_hp <= self.FINISH_HP
                        and self._role(c) == "Farmer"
                        and self._steps(c) <= self.CAVE_ENTRY_MAX
                        and self._hp(c) >= self.MIN_HP_FARMER_FINISH):
                    groups[i] = "cave"

        # 3) Reserve wheat for villagers who will need food next step.
        future_meals = sum(
            1 for i, c in enumerate(comps)
            if groups.get(i) != "eat" and groups.get(i) != "cave"
            and self._steps(c) >= self.RESERVE_THRESHOLD
        )
        future_meals += self._cave_villagers_needing_food(environment)
        reserve = future_meals * self.MEAL_COST

        # 4) Spawn a warrior from surplus wheat using two idle farmers.
        idle_farmers = [i for i, c in enumerate(comps)
                        if i not in groups and self._role(c) == "Farmer"
                        and self._steps(c) < self.EAT_THRESHOLD]
        if (dragon_alive and len(idle_farmers) >= 2
                and budget - reserve >= self.WARRIOR_COST):
            for i in idle_farmers[:2]:
                groups[i] = "spawn warrior"
            budget -= self.WARRIOR_COST

        # 5) Everyone else farms.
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