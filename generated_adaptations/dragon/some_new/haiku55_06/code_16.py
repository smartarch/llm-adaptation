from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed every villager with steps_since_meal >= 1 (most urgent first, wheat permitting).
      - Keep one farmer at home as the wheat supply.
      - Spawn warriors from idle pairs (farmers preferred) through SPAWN_LAST_STEP,
        while leftover wheat covers the cost.
      - Send all other villagers to the cave from LAUNCH_STEP on.
    Cave:
      - Attack by default; retreat at RETREAT_AT steps since meal or at 1 HP.
    Every component is placed into exactly one group per call.
    """

    FEED_AT = 1
    RETREAT_AT = 3
    SPAWN_COST = 12
    SPAWN_LAST_STEP = 15
    LAUNCH_STEP = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding: most urgent first, limited by wheat.
        budget = wheat
        for i in order:
            if budget >= 1 and components[i].steps_since_meal >= self.FEED_AT:
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Keep one farmer at home as the wheat supply.
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        if farmers:
            assignment[farmers[0]] = "farm"
            remaining = [i for i in remaining if i != farmers[0]]

        # 3) Spawn warriors early from idle pairs, farmers preferred.
        if step <= self.SPAWN_LAST_STEP:
            while len(remaining) >= 2 and budget >= self.SPAWN_COST:
                pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
                pair = pool[:2]
                for i in pair:
                    assignment[i] = "spawn warrior"
                remaining = [i for i in remaining if i not in pair]
                budget -= self.SPAWN_COST

        # 4) Everyone else attacks from LAUNCH_STEP on; before that, farm.
        for i in remaining:
            if step >= self.LAUNCH_STEP and components[i].hp >= 1:
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETREAT_AT or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")