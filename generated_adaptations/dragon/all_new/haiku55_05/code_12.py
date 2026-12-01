from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-assault strategy:
      - Early on, farmers are spawned to grow wheat income (a farmer repays
        its 10 wheat in about two steps of farming).
      - Later, warriors are spawned (12 wheat) for damage (3 per attack).
      - Wheat is reserved for every villager who will need a meal soon, so
        spawns never cause starvation.
      - Forced meals and pre-departure meals keep warriors fed.
      - Warriors attack from the Cave while fed and return at CAVE_LIMIT.
      - Every component is assigned exactly once per call.
    """

    MEAL_COST = 1
    FARMER_SPAWN_COST = 10
    WARRIOR_SPAWN_COST = 12
    GROWTH_STEPS = 8        # spawn farmers for growth while step < this
    FORCED_EAT_STEPS = 3    # must eat in the Village at this hunger level
    CAVE_LIMIT = 4          # warriors in the Cave return at this hunger level
    RESERVE_STEPS = 2       # villagers at this hunger level or above reserve a meal
    WARRIOR_EAT_STEPS = 1   # warriors in the Village eat once they are hungry at all

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _steps(c):
        return getattr(c, "steps_since_meal", 0)

    @staticmethod
    def _role(c):
        return getattr(c, "role", "")

    def _population(self, environment):
        """All villagers in the game (village and cave), for observation only."""
        pop = []
        for attr in ("warriors", "farmers"):
            try:
                pop.extend(list(getattr(environment, attr)))
            except TypeError:
                pass
        return pop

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

        # 2) Hungry warriors eat before heading back to the Cave.
        for c in comps:
            if id(c) in assigned:
                continue
            if self._role(c) == "Warrior" and self._steps(c) >= self.WARRIOR_EAT_STEPS:
                if budget >= self.MEAL_COST:
                    assigned[id(c)] = "eat"
                    budget -= self.MEAL_COST

        # 3) Reserve wheat for every villager who will need a meal soon,
        #    wherever they are (village or cave).
        eating_ids = {id(c) for c in comps if assigned.get(id(c)) == "eat"}
        population = self._population(environment)
        pop_ids = {id(c) for c in population}
        reserve = 0
        for c in population:
            if id(c) in eating_ids:
                continue
            if self._steps(c) >= self.RESERVE_STEPS:
                reserve += self.MEAL_COST
        for c in comps:
            if id(c) in eating_ids or id(c) in pop_ids:
                continue
            if self._steps(c) >= self.RESERVE_STEPS:
                reserve += self.MEAL_COST

        # 4) Spawning, gated by the reserve.
        #    Spawn pairs are farmers first so warriors keep attacking.
        spare = budget - reserve
        fed_farmers = [
            c for c in comps
            if id(c) not in assigned
            and self._role(c) == "Farmer"
            and self._steps(c) < self.FORCED_EAT_STEPS
        ]
        fed_warriors = [
            c for c in comps
            if id(c) not in assigned
            and self._role(c) == "Warrior"
            and self._steps(c) < self.FORCED_EAT_STEPS
        ]

        if dragon_alive and len(fed_farmers) >= 2:
            if step < self.GROWTH_STEPS:
                # Growth phase: farmers repay their cost quickly.
                if spare >= self.FARMER_SPAWN_COST:
                    for c in fed_farmers[:2]:
                        assigned[id(c)] = "spawn farmer"
                    spare -= self.FARMER_SPAWN_COST
                    budget -= self.FARMER_SPAWN_COST
            else:
                # Assault phase: warriors for damage.
                if spare >= self.WARRIOR_SPAWN_COST:
                    for c in fed_farmers[:2]:
                        assigned[id(c)] = "spawn warrior"
                    spare -= self.WARRIOR_SPAWN_COST
                    budget -= self.WARRIOR_SPAWN_COST

        # 5) Remaining villagers: fed warriors attack from the Cave, others farm.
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
                # Fed warriors keep hitting the Dragon, avoiding regeneration.
                environment.assign_group(c, "attack")
            else:
                # Farmers should not be in the Cave; send them home.
                environment.assign_group(c, "village")