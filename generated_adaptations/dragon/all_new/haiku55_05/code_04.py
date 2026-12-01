from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Budgeted warrior assault:
      - Wheat is tracked as a budget within each step, so meals and spawns
        never exceed what the farm holds (invalid assignments are avoided).
      - Hungry villagers are fed in order of urgency while wheat lasts.
      - Warriors are spawned from farmer pairs when surplus wheat allows.
      - Fed warriors attack every step (no dragon regeneration); warriors
        return to the Village at 3 steps without a meal.
      - Every component is assigned exactly once per call.
    """

    MEAL_COST = 1
    WARRIOR_SPAWN_COST = 12
    MUST_EAT_STEPS = 3      # must eat in village once this many steps have passed
    CAVE_RETURN_STEPS = 3   # warriors in cave return to village at this hunger level
    EAT_SOON_STEPS = 2      # eat opportunistically from this hunger level if wheat allows

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _steps(c):
        return getattr(c, "steps_since_meal", 0)

    @staticmethod
    def _role(c):
        return getattr(c, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        budget = environment.farm.wheat
        dragon_alive = getattr(environment.dragon, "hp", 100) > 0

        assigned = {}  # id(component) -> group

        # 1) Feeding, most hungry first, limited by the wheat budget.
        hungry = sorted(
            [c for c in comps if self._steps(c) >= self.EAT_SOON_STEPS],
            key=lambda c: self._steps(c),
            reverse=True,
        )
        for c in hungry:
            if budget >= self.MEAL_COST:
                assigned[id(c)] = "eat"
                budget -= self.MEAL_COST
            # Otherwise the villager stays unassigned here and falls through
            # to the farm (or cave logic below) so it keeps producing wheat.

        remaining = [c for c in comps if id(c) not in assigned]

        # 2) Spawn a warrior from a pair of fed villagers if wheat allows.
        if dragon_alive and budget >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [c for c in remaining
                           if self._role(c) == "Farmer" and self._steps(c) < self.EAT_SOON_STEPS]
            fed_warriors = [c for c in remaining
                            if self._role(c) == "Warrior" and self._steps(c) < self.EAT_SOON_STEPS]
            pair = None
            if len(fed_farmers) >= 2:
                pair = fed_farmers[:2]
            elif len(fed_farmers) + len(fed_warriors) >= 2:
                pool = fed_farmers + fed_warriors
                pair = pool[:2]
            if pair is not None:
                for c in pair:
                    assigned[id(c)] = "spawn warrior"
                budget -= self.WARRIOR_SPAWN_COST
                remaining = [c for c in remaining if id(c) not in assigned]

        # 3) Fed warriors attack; everyone else farms.
        for c in remaining:
            if id(c) in assigned:
                continue
            if (dragon_alive and self._role(c) == "Warrior"
                    and self._steps(c) < self.CAVE_RETURN_STEPS):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in comps:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) >= self.CAVE_RETURN_STEPS:
                # Starving soon: go home to eat (starving villagers deal no damage).
                environment.assign_group(c, "village")
            elif self._role(c) == "Warrior":
                environment.assign_group(c, "attack")
            else:
                # Farmers in the cave: attack if fed; they are not sent here by default.
                environment.assign_group(c, "attack")