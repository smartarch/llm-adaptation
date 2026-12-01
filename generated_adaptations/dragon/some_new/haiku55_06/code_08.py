from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers with steps_since_meal >= 2 (most urgent first, wheat permitting).
      - Keep one farmer at home as the wheat supply.
      - Spawn warriors early using two idle, fed villagers when wheat allows.
      - Launch all other healthy, fed villagers to the cave.
    Cave:
      - Attack by default; retreat starving or critically weak villagers.
    Every component is placed into exactly one group per call.
    """

    FEED_THRESHOLD = 2        # eat when steps_since_meal >= 2
    RETREAT_STEPS = 3         # leave cave at this many steps since meal
    SPAWN_STEP_LIMIT = 16     # spawn only in early game
    SPAWN_RESERVE = 2         # wheat kept after spawning
    WARRIOR_MIN_HP = 3
    FARMER_MIN_HP = 2
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n = len(components)
        assignment = {}

        order = sorted(range(n), key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, most urgent first, limited by wheat.
        for i in order:
            if wheat < 1:
                break
            if components[i].steps_since_meal >= self.FEED_THRESHOLD:
                assignment[i] = "eat"
                wheat -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Keep one farmer at home as the wheat supply.
        farmers_rem = [i for i in remaining if components[i].role == "Farmer"]
        farm_worker = farmers_rem[0] if farmers_rem else None
        if farm_worker is not None:
            assignment[farm_worker] = "farm"
            remaining = [i for i in remaining if i != farm_worker]

        # 3) Spawn warriors early using two idle villagers, if affordable.
        if step < self.SPAWN_STEP_LIMIT and len(remaining) >= 2 and wheat >= 12 + self.SPAWN_RESERVE:
            # Prefer farmers as the spawn pair; warriors are better attackers.
            pool = sorted(remaining, key=lambda i: 0 if components[i].role == "Farmer" else 1)
            pair = pool[:2]
            for i in pair:
                assignment[i] = "spawn warrior"
            remaining = [i for i in remaining if i not in pair]
            wheat -= 12

        # 4) Launch healthy villagers to the cave; weak ones stay home.
        for i in remaining:
            c = components[i]
            min_hp = self.WARRIOR_MIN_HP if c.role == "Warrior" else self.FARMER_MIN_HP
            if c.hp >= min_hp:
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