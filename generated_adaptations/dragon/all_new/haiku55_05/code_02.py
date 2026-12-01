from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rotation strategy:
      - Warriors do the damage (3 per attack) and are cycled between Cave and Village.
      - Farmers stay on the farm to produce wheat for meals and new warriors.
      - Any villager at 3+ steps without a meal is sent to eat (starvation occurs at 6).
      - Spare wheat is used to spawn warriors from a pair of farmers.
    """

    EAT_THRESHOLD = 3          # eat before reaching the 6-step starvation limit
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _steps(self, c):
        return getattr(c, "steps_since_meal", 0)

    def _role(self, c):
        return getattr(c, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        dragon_hp = getattr(environment.dragon, "hp", 100)

        # 1) Hungry villagers must eat this step.
        eat = [c for c in comps if self._steps(c) >= self.EAT_THRESHOLD]
        rest = [c for c in comps if self._steps(c) < self.EAT_THRESHOLD]

        # 2) Possibly spawn one warrior from a pair of fed farmers.
        spawn = []
        wheat_after_meals = wheat - len(eat) * self.MEAL_COST
        farmer_pool = [c for c in rest if self._role(c) == "Farmer"]
        if (dragon_hp > 0
                and wheat_after_meals >= self.WARRIOR_SPAWN_COST
                and len(farmer_pool) >= 2):
            spawn = farmer_pool[:2]
            rest = [c for c in rest if c not in spawn]

        # 3) Fed warriors go to the Cave to attack; farmers keep farming.
        cave = []
        farm = []
        for c in rest:
            if self._role(c) == "Warrior" and dragon_hp > 0:
                cave.append(c)
            else:
                farm.append(c)

        for c in eat:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) >= self.EAT_THRESHOLD:
                # Starving soon: return to the Village to eat.
                environment.assign_group(c, "village")
            else:
                # Fed: attack the Dragon (starving villagers would deal no damage).
                environment.assign_group(c, "attack")