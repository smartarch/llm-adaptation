## Diagnosis

The last change made things worse. Requiring three idle farmers before spawning, and keeping one on the farm, slowed warrior production so much that the Dragon was never killed in time (win rate 0%). The Dragon needs roughly 34 warrior attacks, so damage output has to grow quickly. Warriors are the only source of meaningful damage, and each one must be replaced as it goes back to eat.

This version returns to the earlier spawning rule, which produced a 33% win rate, and keeps the starvation protections that pass the constraint tests.

## Changes

1. **Spawn with two idle farmers again.** Warrior production starts as soon as two fed farmers are available and wheat covers the 12-wheat cost plus the reserve. This restores the faster damage ramp.
2. **Reserve threshold of 3.** Only villagers who will need a meal next step are reserved for. This avoids the earlier over-reservation that blocked spawns.
3. **Meals still come first.** Hungry villagers are fed before any spawn decision, so starvation stays covered.
4. **Cave rules unchanged.** Fed warriors (steps ≤ 2, HP ≥ 2) strike. Attackers return at steps 4 to eat, staying inside the 6-step limit.

I can't run the simulator here, so the win rate is not verified. This version is a better trade-off than the last one, but it is still a heuristic.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware warrior rotation:
      - Meals are funded first so no villager starves.
      - Wheat is reserved for villagers who will need a meal next step.
      - Fed warriors strike the Dragon in the Cave.
      - Warriors are spawned from two idle farmers whenever wheat covers
        the cost plus the reserve.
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

        # 3) Reserve wheat only for villagers who will need food next step.
        future_meals = sum(
            1 for i, c in enumerate(comps)
            if groups.get(i) not in ("eat", "cave")
            and self._steps(c) >= self.RESERVE_THRESHOLD
        )
        future_meals += self._cave_villagers_needing_food(environment)
        reserve = future_meals * self.MEAL_COST

        # 4) Spawn a warrior from two idle, fed farmers when wheat allows.
        idle_farmers = [i for i, c in enumerate(comps)
                        if i not in groups and self._role(c) == "Farmer"
                        and self._steps(c) < self.EAT_THRESHOLD]
        if (dragon_alive and len(idle_farmers) >= 2
                and budget >= self.WARRIOR_COST + reserve):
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