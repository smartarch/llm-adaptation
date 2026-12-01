from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Spawn-first economy, then a continuous warrior strike.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - farm: keep one farmer working for wheat income
      - spawn warrior: two free villagers (farmers first) per 12 spare wheat
      - cave: fed warriors (steps <= 2, hp >= 2) attack the dragon
      - farm: everyone else

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3          # eat (village) / return (cave) when this hungry
    CAVE_MAX_STEPS = 2         # only fed villagers are sent to the cave
    WARRIOR_SPAWN_COST = 12
    MIN_HP_TO_CAVE = 2
    MIN_FARMERS_FARMING = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Keep a minimal farm so wheat income never collapses
        farmers = [c for c in pool if c.role == "Farmer"]
        farmers.sort(key=lambda c: c.steps_since_meal)
        farm_must = farmers[:self.MIN_FARMERS_FARMING]
        farm_must_ids = {id(c) for c in farm_must}

        # 3) Spawn warriors from free villagers, farmers first
        spawnable = [c for c in pool
                     if id(c) not in farm_must_ids and c.steps_since_meal <= 2]
        spawnable.sort(key=lambda c: (c.role != "Farmer", c.steps_since_meal))

        spawn_list = []
        while wheat_left >= self.WARRIOR_SPAWN_COST and len(spawnable) >= 2:
            pair = spawnable[:2]
            spawnable = spawnable[2:]
            spawn_list.extend(pair)
            wheat_left -= self.WARRIOR_SPAWN_COST
        spawn_ids = {id(c) for c in spawn_list}

        # 4) Remaining villagers: fed warriors attack, the rest farm
        rest = [c for c in pool
                if id(c) not in farm_must_ids and id(c) not in spawn_ids]
        cave_list = []
        farm_list = list(farm_must)
        for c in rest:
            if (c.role == "Warrior"
                    and c.hp >= self.MIN_HP_TO_CAVE
                    and c.steps_since_meal <= self.CAVE_MAX_STEPS):
                cave_list.append(c)
            else:
                farm_list.append(c)

        # Every component gets exactly one assignment
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_list:
            environment.assign_group(c, "spawn warrior")
        for c in cave_list:
            environment.assign_group(c, "cave")
        for c in farm_list:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")