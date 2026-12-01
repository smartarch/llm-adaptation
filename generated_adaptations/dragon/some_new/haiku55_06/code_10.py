from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed every villager with steps_since_meal >= 1 (most urgent first, wheat permitting).
      - Spawn warriors early (until SPAWN_STEP_LIMIT) with two idle, fed villagers,
        preferring farmers as the spawn pair.
      - Keep one farmer on the farm when wheat is low.
      - Send all other healthy villagers to the cave.
    Cave:
      - Attack by default; retreat when steps_since_meal >= RETREAT_STEPS or HP is critical.
    Every component is placed into exactly one group per call.
    """

    SPAWN_STEP_LIMIT = 14
    SPAWN_COST = 12
    RETREAT_STEPS = 3
    LOW_WHEAT = 6
    WARRIOR_RETREAT_HP = 1
    FARMER_RETREAT_HP = 1
    MIN_HP_TO_GO = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feed everyone who has eaten more than 0 steps ago, most urgent first.
        budget = wheat
        for i in order:
            if budget < 1:
                break
            if components[i].steps_since_meal >= 1:
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawn a warrior early if affordable (needs two villagers in the spawn group).
        if step <= self.SPAWN_STEP_LIMIT and budget >= self.SPAWN_COST and len(remaining) >= 2:
            # Prefer farmers as the spawn pair; warriors are better attackers.
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 3) Keep one farmer at home if wheat is low.
        if budget < self.LOW_WHEAT:
            farmers = [i for i in remaining if components[i].role == "Farmer"]
            if farmers:
                assignment[farmers[0]] = "farm"
                remaining = [i for i in remaining if i != farmers[0]]

        # 4) Everyone else goes to the cave if healthy, otherwise farms.
        for i in remaining:
            if components[i].hp >= self.MIN_HP_TO_GO:
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            needs_food = c.steps_since_meal >= self.RETREAT_STEPS
            if c.role == "Warrior":
                too_weak = c.hp <= self.WARRIOR_RETREAT_HP
            else:
                too_weak = c.hp <= self.FARMER_RETREAT_HP

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")