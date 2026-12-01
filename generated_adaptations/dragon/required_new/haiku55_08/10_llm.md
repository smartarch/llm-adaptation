## Diagnosis

The starvation failure happens in the no-warrior start. Spawning used wheat down to 0, and the next step's meals could not be paid. The reserve only counted villagers at `steps_since_meal >= 3`, so villagers at 2 steps, who would need a meal one step later, were ignored. Also, the wheat produced by farming in the same step is uncertain, so the reserve should not rely on it.

The "Dragon must be killed" failures remain. I can't simulate the game here, so the changes below focus on the starvation constraint, which I can verify.

## Changes

1. **Wider reserve.** Any villager, in the Village or the Cave, whose `steps_since_meal >= 2` is counted as needing a meal soon. The reserve covers all of them, not just those at 3 or more.
2. **Spawn margin.** A spawn happens only if the wheat left after meals and reserve covers the 12-wheat cost plus one extra wheat. This avoids spending to exactly zero.
3. **Meal priority kept.** Meals are still assigned first, most starved first.

The trade-off is fewer spawns early on, which may slow the damage ramp. Starvation losses are a bigger problem than a slower attack, so this is the safer setting.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware warrior rotation with a conservative wheat reserve:
      - Meals are funded first so no villager starves.
      - Wheat is reserved for every villager (Village or Cave) that will
        need a meal soon, so the stock never runs out for next step's meals.
      - Warriors fed in the last 2 steps strike the Dragon.
      - Farmers join the strike only when the Dragon is nearly dead.
      - Warriors are spawned only from surplus wheat, with a safety margin.
      - Every component is assigned exactly once per step.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    RESERVE_THRESHOLD = 2      # will need food soon if steps >= this
    CAVE_ENTRY_MAX = 2         # enter cave if fed within this many steps
    CAVE_STAY_MAX = 3          # keep attacking while steps_since_meal <= this
    MIN_HP_FOR_CAVE = 2
    FINISH_HP = 12             # farmers join the attack when Dragon hp <= this
    MIN_HP_FARMER_FINISH = 3
    WARRIOR_COST = 12
    MEAL_COST = 1
    SPAWN_MARGIN = 1           # extra wheat kept beyond spawn cost and reserve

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
        """All cave villagers that will need a meal soon after returning."""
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

        # 3) Reserve wheat for every villager who will need food soon.
        #    Village villagers not eating now, plus cave villagers.
        future_meals = sum(
            1 for i, c in enumerate(comps)
            if groups.get(i) not in ("eat", "cave")
            and self._steps(c) >= self.RESERVE_THRESHOLD
        )
        future_meals += self._cave_villagers_needing_food(environment)
        reserve = future_meals * self.MEAL_COST

        # 4) Spawn a warrior from surplus wheat using two idle farmers.
        idle_farmers = [i for i, c in enumerate(comps)
                        if i not in groups and self._role(c) == "Farmer"
                        and self._steps(c) < self.EAT_THRESHOLD]
        needed = self.WARRIOR_COST + reserve + self.SPAWN_MARGIN
        if dragon_alive and len(idle_farmers) >= 2 and budget >= needed:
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