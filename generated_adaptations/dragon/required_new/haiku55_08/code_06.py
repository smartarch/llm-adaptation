from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budget-aware warrior rotation:
      - Meals are funded first so no villager starves.
      - Wheat is reserved for villagers who will need a meal soon,
        including warriors currently in the Cave.
      - Warriors that were fed recently strike the Dragon in the Cave.
      - Warriors are spawned only from surplus wheat.
      - Every component is assigned exactly once per step.
    """

    EAT_THRESHOLD = 2        # village: eat when steps_since_meal >= this
    RESERVE_THRESHOLD = 3    # will need food next step if steps >= this
    CAVE_ENTRY_MAX = 1       # enter cave only if fed within this many steps
    CAVE_STAY_MAX = 3        # keep attacking while steps_since_meal <= this
    MIN_HP_FOR_CAVE = 3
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
        dragon_alive = self._dragon_alive(environment)

        # 1) Meals first, most starved villagers served first.
        hungry = [i for i, c in enumerate(comps) if self._steps(c) >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda i: -self._steps(comps[i]))
        for i in hungry:
            if budget >= self.MEAL_COST:
                groups[i] = "eat"
                budget -= self.MEAL_COST
            else:
                # Cannot afford a meal; keep farming so wheat is produced.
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

        # 3) Reserve wheat for villagers who will need food next step.
        future_meals = sum(
            1 for i, c in enumerate(comps)
            if groups.get(i) != "eat" and self._steps(c) >= self.RESERVE_THRESHOLD
            and groups.get(i) != "cave"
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