import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency, never exceeding available wheat.
      - Spawn one warrior per step (pair in spawn group) while early and affordable.
      - Launch fed, healthy warriors early; farmers join later to add damage.
      - Keep one villager at home as a guard/farmer.
    Cave:
      - Attack with everyone healthy and fed; retreat starving or weak villagers.
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 4          # must eat now if wheat allows
    SOFT_FEED = 2            # eat if wheat is above reserve
    RETREAT_STEPS = 3        # leave cave at this many steps since meal
    SPAWN_STEP_LIMIT = 16
    WARRIOR_LAUNCH_STEP = 4
    FARMER_LAUNCH_STEP = 10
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
        reserve = self._reserve(n)

        # 1) Feeding, limited by wheat.
        for i in order:
            s = components[i].steps_since_meal
            if wheat < 1:
                break
            if s >= self.URGENT_FEED or (s >= self.SOFT_FEED and wheat > reserve):
                assignment[i] = "eat"
                wheat -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawn one warrior per step while early and affordable.
        if step < self.SPAWN_STEP_LIMIT and len(remaining) >= 2 and wheat >= 12 + reserve:
            farmers = [i for i in remaining if components[i].role == "Farmer"]
            warriors = [i for i in remaining if components[i].role == "Warrior"]
            pair = (farmers + warriors)[:2]
            if len(pair) == 2:
                for i in pair:
                    assignment[i] = "spawn warrior"
                remaining = [i for i in remaining if i not in pair]
                wheat -= 12

        # 3) Launch fed, healthy villagers; keep one guard at home.
        candidates = []
        for i in remaining:
            c = components[i]
            if c.steps_since_meal >= self.SOFT_FEED:
                continue
            if c.role == "Warrior" and step >= self.WARRIOR_LAUNCH_STEP and c.hp >= self.WARRIOR_MIN_HP:
                candidates.append(i)
            elif c.role == "Farmer" and step >= self.FARMER_LAUNCH_STEP and c.hp >= self.FARMER_MIN_HP:
                candidates.append(i)

        # Keep at least one villager in the village.
        max_away = max(0, len(remaining) - 1)
        candidates.sort(key=lambda i: 0 if components[i].role == "Warrior" else 1)
        go_cave = set(candidates[:max_away])

        for i in remaining:
            assignment[i] = "cave" if i in go_cave else "farm"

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

    @staticmethod
    def _reserve(n_village: int) -> int:
        return max(1, math.ceil(n_village / 3))