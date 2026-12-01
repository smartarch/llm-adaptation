## Diagnosis

The starvation and wheat-budget constraints pass in every scenario. The four remaining failures all require killing the Dragon within 30 steps. The Dragon has 100 HP and warriors deal 3 damage per attack, so the fight needs about 34 warrior attacks. The current cave rule sends warriors home at `steps_since_meal >= 4`, which leaves them in the Cave for only about two attack steps per cycle. That shortage of attack-steps is the main bottleneck.

I can't run the simulator here, so this change is a reasoned adjustment, not a verified result.

## Change

1. **Longer cave stay.** Warriors keep attacking while `steps_since_meal <= 4` and return at 5. A villager that returns at 5 is still in the village with a meal due, and the eat rule (`steps_since_meal >= 2`) sends it to "eat" before it reaches the 6-step limit. The reserve already counts cave villagers with `steps_since_meal >= 1`, so the wheat for these meals is set aside in advance.
2. **Warriors enter from a fresh meal.** Entry still requires `steps_since_meal <= 2`, so every cave trip starts well inside the starvation window.
3. **Everything else unchanged.** Meals come first, spawns use the reserve and a one-wheat margin, and farmers join the strike when the Dragon is at 25 HP or less.

The risk is that a warrior returning at 5 steps finds too little wheat for its meal. The reserve is meant to prevent that, but it is not proven.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware warrior rotation with longer cave stays:
      - Meals are funded first so no villager starves.
      - Wheat is reserved for every unfed villager (Village or Cave), so
        next step's meals can always be paid.
      - Fed warriors enter the Cave and keep attacking until they have
        gone 4 steps without eating; they return at 5 to eat.
      - Fed farmers join the strike once the Dragon is at 25 HP or less.
      - Warriors are spawned from two idle farmers only when wheat covers
        the cost, the reserve, and a safety margin.
      - Every component is assigned exactly once per step.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    RESERVE_THRESHOLD = 1      # any unfed villager may need food soon
    SPAWN_MARGIN = 1           # extra wheat kept beyond cost and reserve
    CAVE_ENTRY_MAX = 2         # enter cave if fed within this many steps
    CAVE_STAY_MAX = 4          # keep attacking while steps_since_meal <= this
    MIN_HP_FOR_CAVE = 2
    FINISH_HP = 25             # farmers join the attack when Dragon hp <= this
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

        # 2) Strike group: fed warriors, plus fed farmers when the Dragon is low.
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