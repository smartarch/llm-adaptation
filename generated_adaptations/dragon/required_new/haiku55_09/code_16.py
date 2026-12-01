from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Continuous Warrior strike with frequent feeding.

    Village:
      - Feed every villager with steps_since_meal >= 1, hungriest first,
        limited by wheat (a meal costs 1 wheat).
      - Spawn Warriors from two farmers while wheat covers the cost plus a
        meal for every villager, until SPAWN_CUTOFF_STEP.
      - Fed, healthy Warriors (steps_since_meal == 0) go to the Cave.
      - Everyone else farms.
    Cave:
      - Healthy Warriors attack every step.
      - Warriors at RETURN_THRESHOLD steps without a meal, or with HP <= 2,
        return to the Village.
    Every component is assigned exactly once in every step.
    """

    RETURN_THRESHOLD = 3       # leave the Cave when hunger reaches this level
    MIN_HP_TO_FIGHT = 3        # retreat at or below HP 2 (a Dragon hit deals 1)
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        assigned = {}

        # 1) Feeding: hungriest first, limited by wheat.
        by_hunger = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in by_hunger:
            if c.steps_since_meal >= 1 and budget >= 1:
                assigned[id(c)] = "eat"
                budget -= 1

        not_fed = [c for c in components if id(c) not in assigned]

        # 2) Spawning: keep one meal in reserve for every villager.
        spawners = [c for c in not_fed if c.role == "Farmer"]
        if (step < self.SPAWN_CUTOFF_STEP
                and len(spawners) >= 2
                and budget - self.WARRIOR_COST >= len(components)):
            for c in spawners[:2]:
                assigned[id(c)] = "spawn warrior"
            budget -= self.WARRIOR_COST

        # 3) Strike or farm for everyone else.
        for c in components:
            if id(c) in assigned:
                continue
            if (c.role == "Warrior"
                    and c.hp >= self.MIN_HP_TO_FIGHT
                    and c.steps_since_meal == 0):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp < self.MIN_HP_TO_FIGHT:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")