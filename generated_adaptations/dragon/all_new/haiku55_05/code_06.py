from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Long-stay warrior assault:
      - Warriors stay in the Cave while steps_since_meal < CAVE_LIMIT, so each
        trip yields several attacks instead of one or two.
      - Warriors eat in the Village before leaving (one meal per trip).
      - Wheat is tracked as a budget within a step; forced meals are funded
        first, then opportunistic meals, then warrior spawns.
      - Farmers stay on the farm (wheat income) and pair up to spawn warriors
        when surplus wheat allows.
      - Every component is assigned exactly once per call.
    """

    MEAL_COST = 1
    WARRIOR_SPAWN_COST = 12
    FORCED_EAT_STEPS = 4    # must eat in Village at this hunger level
    CAVE_LIMIT = 4          # warriors in Cave return to Village at this hunger level
    EAT_SOON_STEPS = 1      # warriors eat once they have been away from a meal for a step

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

        assigned = {}  # id(component) -> group name

        # 1) Forced meals: most hungry first, funded before anything else.
        forced = sorted(
            [c for c in comps if self._steps(c) >= self.FORCED_EAT_STEPS],
            key=lambda c: self._steps(c),
            reverse=True,
        )
        for c in forced:
            if budget >= self.MEAL_COST:
                assigned[id(c)] = "eat"
                budget -= self.MEAL_COST

        # 2) Opportunistic meals for warriors about to leave (they cannot eat in the Cave).
        for c in comps:
            if id(c) in assigned:
                continue
            if self._role(c) == "Warrior" and self._steps(c) >= self.EAT_SOON_STEPS:
                if budget >= self.MEAL_COST:
                    assigned[id(c)] = "eat"
                    budget -= self.MEAL_COST

        # 3) Warrior spawn from a pair of fed farmers, if surplus wheat allows.
        if dragon_alive and budget >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [c for c in comps
                           if id(c) not in assigned
                           and self._role(c) == "Farmer"
                           and self._steps(c) < self.FORCED_EAT_STEPS]
            if len(fed_farmers) >= 2:
                for c in fed_farmers[:2]:
                    assigned[id(c)] = "spawn warrior"
                budget -= self.WARRIOR_SPAWN_COST

        # 4) Remaining villagers: fed warriors attack from the Cave, others farm.
        for c in comps:
            if id(c) in assigned:
                continue
            if (dragon_alive and self._role(c) == "Warrior"
                    and self._steps(c) < self.CAVE_LIMIT):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in comps:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) >= self.CAVE_LIMIT:
                # Return to eat before reaching the 6-step starvation limit.
                environment.assign_group(c, "village")
            elif self._role(c) == "Warrior":
                # Fed warriors keep hitting the Dragon, avoiding regeneration.
                environment.assign_group(c, "attack")
            else:
                # Farmers should not be in the Cave; send them home to farm.
                environment.assign_group(c, "village")