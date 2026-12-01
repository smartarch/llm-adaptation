from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Greedy 'feed-then-strike' strategy:
    - Village: feed villagers that are getting hungry, spawn warriors when wheat allows,
      send freshly fed warriors to the Cave, and farm with everyone else.
    - Cave: attack with everyone who is not close to starving; return hungry villagers
      to the Village to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat when this many steps have passed without a meal
    RETURN_THRESHOLD_CAVE = 3   # go back to eat when this many steps have passed
    SPAWN_COST_WARRIOR = 12
    SPAWN_GROUP_SIZE = 2
    CAVE_READY_STEPS = 1        # warriors this fresh (or fresher) may leave for the Cave

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assignments = {}

        # 1) Feed hungry villagers first (each meal costs 1 wheat).
        remaining = []
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE:
                assignments[c] = "eat"
                wheat -= 1
            else:
                remaining.append(c)

        # 2) Spawn a warrior if enough wheat is left and two villagers are available.
        spawn_candidates = [c for c in remaining if c.role == "Warrior"] + \
                           [c for c in remaining if c.role != "Warrior"]
        if wheat >= self.SPAWN_COST_WARRIOR and len(remaining) >= self.SPAWN_GROUP_SIZE:
            # Prefer farmers as spawn inputs so that warriors stay available for the Cave.
            spawners = [c for c in remaining if c.role != "Warrior"][:self.SPAWN_GROUP_SIZE]
            if len(spawners) < self.SPAWN_GROUP_SIZE:
                spawners = spawn_candidates[:self.SPAWN_GROUP_SIZE]
            for c in spawners:
                assignments[c] = "spawn warrior"
            remaining = [c for c in remaining if c not in spawners]
            wheat -= self.SPAWN_COST_WARRIOR

        # 3) Send fresh warriors to the Cave; farm with everyone else.
        for c in remaining:
            if c.role == "Warrior" and c.steps_since_meal <= self.CAVE_READY_STEPS:
                assignments[c] = "cave"
            else:
                assignments[c] = "farm"

        # Every component must be assigned exactly once.
        for c in components:
            environment.assign_group(c, assignments[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")