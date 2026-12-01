from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Reserve-aware warrior assault:
      - Forced meals (steps_since_meal >= FORCED_EAT_STEPS) are funded first.
      - Wheat is reserved for meals due next step before any warrior spawn,
        so the budget never drops to a level that causes starvation.
      - Warriors eat before leaving for the Cave and stay there while fed,
        attacking every step (no dragon regeneration).
      - Farmers farm and pair up to spawn warriors when surplus allows.
      - Every component is assigned exactly once per call.
    """

    MEAL_COST = 1
    WARRIOR_SPAWN_COST = 12
    FORCED_EAT_STEPS = 3    # must eat in the Village at this hunger level
    CAVE_LIMIT = 4          # warriors in the Cave return at this hunger level
    WARRIOR_EAT_STEPS = 1   # warriors in the Village eat once they are hungry at all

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

        # 1) Forced meals, most hungry first.
        forced = sorted(
            [c for c in comps if self._steps(c) >= self.FORCED_EAT_STEPS],
            key=lambda c: self._steps(c),
            reverse=True,
        )
        for c in forced:
            if budget >= self.MEAL_COST:
                assigned[id(c)] = "eat"
                budget -= self.MEAL_COST

        # 2) Warriors that are hungry eat before going back to the Cave.
        for c in comps:
            if id(c) in assigned:
                continue
            if self._role(c) == "Warrior" and self._steps(c) >= self.WARRIOR_EAT_STEPS:
                if budget >= self.MEAL_COST:
                    assigned[id(c)] = "eat"
                    budget -= self.MEAL_COST

        # 3) Reserve wheat for meals due next step, then spawn if surplus remains.
        #    Villagers not eating now who will reach the forced threshold soon.
        next_due = sum(
            1 for c in comps
            if id(c) not in assigned and self._steps(c) >= self.FORCED_EAT_STEPS - 1
        )
        # Villagers that just ate will be at 1 step next turn; they are not counted.
        reserve = next_due * self.MEAL_COST

        if dragon_alive and budget - reserve >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [
                c for c in comps
                if id(c) not in assigned
                and self._role(c) == "Farmer"
                and self._steps(c) < self.FORCED_EAT_STEPS
            ]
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
                # Return to the Village to eat before the 6-step limit.
                environment.assign_group(c, "village")
            elif self._role(c) == "Warrior":
                environment.assign_group(c, "attack")
            else:
                # Farmers should not be in the Cave; send them home.
                environment.assign_group(c, "village")