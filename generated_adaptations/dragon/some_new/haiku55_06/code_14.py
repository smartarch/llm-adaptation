import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency; always feed those at >= URGENT_FEED steps,
        feed those at >= 1 step only if wheat is above a reserve.
      - Spawn warriors from idle pairs (farmers preferred) only with leftover wheat
        after meals, keeping a reserve of one wheat per villager.
      - Keep one farmer at home as the wheat supply.
      - From LAUNCH_STEP on, send healthy, recently fed villagers to the cave.
    Cave:
      - Attack by default; retreat at RETREAT_STEPS since meal or at 1 HP.
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 3
    RETREAT_STEPS = 3
    LAUNCH_STEP = 4
    SPAWN_COST = 12
    SPAWN_STEP_LIMIT = 24
    RECENT_MEAL = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}
        reserve = max(1, n)

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, most urgent first.
        budget = wheat
        for i in order:
            s = components[i].steps_since_meal
            if budget < 1:
                break
            if s >= self.URGENT_FEED or (s >= 1 and budget > reserve):
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Keep one farmer at home as the wheat supply.
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        if farmers:
            assignment[farmers[0]] = "farm"
            remaining = [i for i in remaining if i != farmers[0]]

        # 3) Spawn warriors from idle pairs with leftover wheat.
        while (step <= self.SPAWN_STEP_LIMIT and len(remaining) >= 2
               and budget >= self.SPAWN_COST + reserve):
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 4) Launch healthy, recently fed villagers; everyone else farms.
        for i in remaining:
            c = components[i]
            if (step >= self.LAUNCH_STEP and c.hp >= 1
                    and c.steps_since_meal <= self.RECENT_MEAL):
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETREAT_STEPS or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")