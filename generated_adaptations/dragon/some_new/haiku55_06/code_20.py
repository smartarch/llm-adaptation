import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency: steps >= URGENT_FEED always, steps >= 1 when wheat is above reserve.
      - Spawn warriors from idle farmer pairs while leftover wheat covers the cost plus reserve.
      - Keep at least one farmer farming at all times.
      - Healthy, recently fed warriors go to the cave; farmers stay home.
    Cave:
      - Warriors attack; retreat at RETREAT_AT steps since meal or at 1 HP.
      - Farmers are sent home (they are too fragile for the dragon's area attack).
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 3
    RETREAT_AT = 3
    SPAWN_COST = 12
    SPAWN_LAST_STEP = 20
    LAUNCH_STEP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}
        reserve = max(1, math.ceil(n / 2))

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, most urgent first.
        budget = wheat
        for i in order:
            if budget < 1:
                break
            s = components[i].steps_since_meal
            if s >= self.URGENT_FEED or (s >= 1 and budget > reserve):
                assignment[i] = "eat"
                budget -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawn warriors from idle farmer pairs while wheat allows.
        farmers = [i for i in remaining if components[i].role == "Farmer"]
        while (step <= self.SPAWN_LAST_STEP and len(farmers) >= 3
               and budget >= self.SPAWN_COST + reserve):
            # Keep at least one farmer producing wheat.
            pair = farmers[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            farmers = farmers[2:]
            remaining = [i for i in remaining if i not in pair]
            budget -= self.SPAWN_COST

        # 3) Everyone else: healthy, fed warriors go to the cave; the rest farm.
        for i in remaining:
            c = components[i]
            if (c.role == "Warrior" and step >= self.LAUNCH_STEP
                    and c.hp >= 1 and c.steps_since_meal < self.URGENT_FEED):
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.RETREAT_AT or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")