from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-focused strike with budgeted feeding and wheat reserves.

    Village:
      - Feed the hungriest villagers first, never exceeding available wheat
        (an invalid "eat" assignment is rejected and leaves the villager unassigned).
      - Spawn Warriors from pairs of fed Farmers only when wheat covers the
        cost plus the meals due next step.
      - Fed, healthy Warriors go to the Cave; everyone else farms.
    Cave:
      - Warriors attack while fed and healthy.
      - Hungry or fragile villagers return to the Village.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2      # feed in the Village once this many steps have passed without a meal
    RETURN_THRESHOLD = 3    # leave the Cave at this hunger level (travel + eat must fit in 6 steps)
    MIN_HP_TO_FIGHT = 3     # below this, a villager retreats (Dragon hits for 1 damage)
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 22  # late Warriors cannot contribute enough damage before step 30

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        assigned = {}

        # 1) Feeding: hungriest first, limited by the wheat budget.
        # Anyone who has reached the starvation edge is fed first.
        by_hunger = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in by_hunger:
            if c.steps_since_meal >= self.FEED_THRESHOLD and budget >= 1:
                assigned[id(c)] = "eat"
                budget -= 1

        fed_now = [c for c in components if id(c) in assigned]
        not_fed = [c for c in components if id(c) not in assigned]

        # 2) Reserve: meals that will be due next step (not fed this step).
        due_next_step = sum(
            1 for c in not_fed if c.steps_since_meal + 1 >= self.FEED_THRESHOLD
        )
        # Spawn Warriors from pairs of fed farmers if the reserve still covers the next step.
        spawners = [c for c in not_fed if c.role == "Farmer" and c.steps_since_meal < self.FEED_THRESHOLD]
        if (step < self.SPAWN_CUTOFF_STEP
                and len(spawners) >= 2
                and budget - self.WARRIOR_COST >= due_next_step):
            for c in spawners[:2]:
                assigned[id(c)] = "spawn warrior"
                budget -= 0  # spawning cost is paid by the game; reserve already checked
            budget -= self.WARRIOR_COST

        # 3) Strike and farm for everyone else.
        for c in components:
            if id(c) in assigned:
                continue
            if (c.role == "Warrior"
                    and c.hp > self.MIN_HP_TO_FIGHT
                    and c.steps_since_meal < self.FEED_THRESHOLD):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp <= self.MIN_HP_TO_FIGHT:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                # Farmers in the Cave deal only 1 damage; keep them fed and safe.
                environment.assign_group(c, "cave")