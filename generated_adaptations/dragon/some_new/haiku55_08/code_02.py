from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Rotating strategy:
      - Warriors cycle between Cave (attack) and Village (eat), staggered so
        that the Dragon is attacked on most steps (avoids its regeneration).
      - Farmers stay on the farm to supply wheat for meals.
      - Early in the game, spare farmers spawn an extra warrior when wheat allows.
      - Villagers are sent to eat before they reach the 6-step starvation limit.
    """

    EAT_THRESHOLD = 2        # village: eat when steps_since_meal >= 2
    CAVE_EXIT_THRESHOLD = 3  # cave: return to village when steps_since_meal >= 3
    MIN_HP_TO_ATTACK = 3     # warriors with <= 2 HP retreat to the village
    SPAWN_STEP_LIMIT = 10
    SPAWN_WHEAT_MIN = 14     # 12 for a warrior plus a reserve for meals

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        remaining_wheat = wheat

        hungry = []
        healthy = []
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                hungry.append(c)
            else:
                healthy.append(c)

        # 1) Eat (each meal consumes 1 wheat)
        fed = []
        for c in hungry:
            if remaining_wheat >= 1:
                environment.assign_group(c, "eat")
                remaining_wheat -= 1
                fed.append(c)
            else:
                # no food available: keep farming to produce wheat
                environment.assign_group(c, "farm")

        assigned = set(id(c) for c in fed)
        assigned.update(id(c) for c in hungry if id(c) not in assigned)

        # 2) Early spawn of an extra warrior using two idle farmers
        spawn_done = False
        if step <= self.SPAWN_STEP_LIMIT and remaining_wheat >= self.SPAWN_WHEAT_MIN:
            spawn_candidates = [
                c for c in healthy
                if c.role == "Farmer" and c.steps_since_meal < self.EAT_THRESHOLD
            ]
            if len(spawn_candidates) >= 2:
                for c in spawn_candidates[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                spawn_done = True

        # 3) Warriors that are fed and healthy go to the cave; others farm
        for c in healthy:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_ATTACK:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            needs_food = c.steps_since_meal >= self.CAVE_EXIT_THRESHOLD
            too_weak = c.role == "Warrior" and c.hp < self.MIN_HP_TO_ATTACK

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                # farmers are poor attackers; keep them out of the fight
                environment.assign_group(c, "village")