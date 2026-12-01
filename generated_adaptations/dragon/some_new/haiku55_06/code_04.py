import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Village:
      - Feed villagers by urgency, never exceeding the available wheat.
      - Spawn warriors (preferring farmers as the spawn pair) while keeping
        a wheat reserve for upcoming meals.
      - Launch warriors to the cave once there are enough of them or late enough.
      - Everyone else farms.
    Cave:
      - Retreat villagers that are close to starving or badly hurt.
      - Everyone else attacks, so the Dragon never regenerates.
    Every component is placed into exactly one group per call.
    """

    URGENT_FEED = 5          # must eat now if wheat allows
    SOFT_FEED = 2            # eat if wheat is above reserve
    RETREAT_STEPS = 3        # leave cave at this many steps since meal
    SPAWN_STEP_LIMIT = 22
    LAUNCH_WARRIORS = 3
    LAUNCH_STEP = 12
    WARRIOR_MIN_HP = 3
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        n_village = len(components)

        assignment = {}  # index -> group

        # Most urgent first.
        order = sorted(range(n_village),
                       key=lambda i: -components[i].steps_since_meal)

        # 1) Feeding, limited by available wheat.
        for i in order:
            s = components[i].steps_since_meal
            if wheat < 1:
                break
            if s >= self.URGENT_FEED or (s >= self.SOFT_FEED and wheat > self._reserve(n_village)):
                assignment[i] = "eat"
                wheat -= 1

        remaining = [i for i in order if i not in assignment]

        # 2) Spawning: needs two villagers in the spawn group plus wheat.
        reserve = self._reserve(n_village)
        if step < self.SPAWN_STEP_LIMIT and len(remaining) >= 2:
            farmers = [i for i in remaining if components[i].role == "Farmer"]
            warriors = [i for i in remaining if components[i].role == "Warrior"]
            pair = (farmers + warriors)[:2]
            cost = 12 if all(components[i].role == "Warrior" for i in pair) else 10
            if len(pair) == 2 and wheat >= cost + reserve:
                # Spawn a warrior if affordable and the pair is not both farmers
                # wasting value; otherwise spawn a farmer (cheaper).
                if wheat >= 12 + reserve:
                    group = "spawn warrior"
                    cost = 12
                else:
                    group = "spawn farmer"
                    cost = 10
                if wheat >= cost + reserve:
                    for i in pair:
                        assignment[i] = group
                    remaining = [i for i in remaining if i not in pair]
                    wheat -= cost

        # 3) Launch warriors or keep farming.
        launch = (total_warriors >= self.LAUNCH_WARRIORS) or (step >= self.LAUNCH_STEP)
        for i in remaining:
            c = components[i]
            if (c.role == "Warrior" and launch
                    and c.hp >= self.WARRIOR_MIN_HP
                    and c.steps_since_meal < self.SOFT_FEED):
                assignment[i] = "cave"
            else:
                assignment[i] = "farm"

        # 4) Apply every assignment exactly once.
        for i in range(n_village):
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
        # Wheat kept back for upcoming meals (roughly one meal per villager every few steps).
        return max(1, math.ceil(n_village / 3))