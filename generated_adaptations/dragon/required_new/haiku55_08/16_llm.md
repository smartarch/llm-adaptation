## Diagnosis

The remaining starvation failure happens in the no-warrior start. Spawning spends wheat down to zero, so the next step's meals can't be paid. My reserve only counted villagers at `steps_since_meal >= 3`, but villagers at 1 or 2 steps will also need food within the starvation window. Warriors returning from the Cave are counted only when they are already at 3 or more steps, so they can be missed too.

## Changes

1. **Broader reserve.** Every villager not eating this step, in the Village or the Cave, with `steps_since_meal >= 1` reserves one wheat. Anyone fed this step is already covered by the meal count.
2. **Spawn margin.** A spawn needs the warrior cost, the full reserve, and one extra wheat. This stops spending to exactly zero.
3. **Meals still come first,** so hungry villagers are fed before any spawn decision.

The cost is slower warrior production, so the win rate may drop. I can't run the simulator here, so this is unverified. Starvation is the failure mode that loses games outright, so I'm prioritizing it.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware warrior rotation with a conservative wheat reserve:
      - Meals are funded first so no villager starves.
      - Wheat is reserved for every villager not fed this step (Village or
        Cave), so next step's meals can always be paid.
      - Fed warriors strike the Dragon in the Cave.
      - Warriors are spawned from two idle farmers only when wheat covers
        the cost, the reserve, and a safety margin.
      - Every component is assigned exactly once per step.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    RESERVE_THRESHOLD = 1      # any unfed villager may need food soon
    SPAWN_MARGIN = 1           # extra wheat kept beyond cost and reserve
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
        """Cave villagers (any role) that have not eaten recently."""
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

        # 3) Reserve wheat for every unfed villager who may need food next step.
        #    Village villagers not eating now (includes those sent to the cave
        #    this step, since they will be unfed later) plus cave villagers.
        village_unfed = sum(
            1 for i, c in enumerate(comps)
            if groups.get(i) != "eat" and self._steps(c) >= self.RESERVE_THRESHOLD
        )
        reserve = (village_unfed + self._cave_villagers_needing_food(environment)) * self.MEAL_COST

        # 4) Spawn a warrior from two idle, fed farmers when wheat covers
        #    the cost, the reserve, and the safety margin.
        idle_farmers = [i for i, c in enumerate(comps)
                        if i not in groups and self._role(c) == "Farmer"
                        and self._steps(c) < self.EAT_THRESHOLD]
        if (dragon_alive and len(idle_farmers) >= 2
                and budget >= self.WARRIOR_COST + reserve + self.SPAWN_MARGIN):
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