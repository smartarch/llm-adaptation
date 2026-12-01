import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers with steps_since_meal >= FEED_THRESHOLD (most urgent first).
      - Spawn warriors early and during the assault whenever wheat allows,
        using idle villagers as the spawn pair (farmers preferred).
      - Launch all healthy villagers to the cave from LAUNCH_STEP on,
        keeping one farmer at home to produce wheat.
    Cave:
      - Attack by default; retreat when steps_since_meal >= RETREAT_STEPS
        or HP is critical.
    Every component is placed into exactly one group per call.
    """

    FEED_THRESHOLD = 2
    RETREAT_STEPS = 3
    LAUNCH_STEP = 6
    SPAWN_COST = 12
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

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
            if budget < 1:
                break
            if components[i].steps_since_meal >= self.FEED_THRESHOLD:
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawning: take idle pairs (farmers first) while wheat allows.
        # Keep a small reserve of one wheat per villager for upcoming meals.
        reserve = math.ceil(n / 3)
        while len(remaining) >= 2 and budget >= self.SPAWN_COST + reserve and step <= 20:
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 3) Keep one farmer at home as the wheat supply.
        farm_worker = None
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        if farmers and (step < self.LAUNCH_STEP or budget < n):
            farm_worker = farmers[0]
            assignment[farm_worker] = "farm"
            remaining = [i for i in remaining if i != farm_worker]

        # 4) Assault: launch everyone else from LAUNCH_STEP on; before that, farm.
        for i in remaining:
            if step >= self.LAUNCH_STEP and components[i].hp >= 1:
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