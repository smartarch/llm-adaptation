from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-first economy with a no-warrior fallback.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - spawn warrior: pairs of spawn-eligible villagers (farmers first) while
        spare wheat covers the 12-wheat warrior cost
      - cave: fed warriors (steps <= 2, hp >= 2)
      - farm: everyone else, keeping one farmer on the farm when possible

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    CAVE_MAX_STEPS = 2
    WARRIOR_SPAWN_COST = 12
    MIN_HP_TO_CAVE = 2
    SPAWN_MAX_STEPS = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        no_warriors = (len(environment.warriors) == 0)

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn candidates: fed villagers, farmers first (warriors are the attackers)
        candidates = [c for c in pool if c.steps_since_meal <= self.SPAWN_MAX_STEPS]
        candidates.sort(key=lambda c: (c.role != "Farmer", c.steps_since_meal))

        # Keep one farmer on the farm unless there is no warrior at all
        farm_keep = []
        if not no_warriors:
            farmer_cands = [c for c in candidates if c.role == "Farmer"]
            all_farmers = [c for c in pool if c.role == "Farmer"]
            if len(all_farmers) <= 2 and farmer_cands:
                farm_keep = [farmer_cands[0]]
                candidates = [c for c in candidates if c is not farm_keep[0]]

        spawn_list = []
        while wheat_left >= self.WARRIOR_SPAWN_COST and len(candidates) >= 2:
            pair = candidates[:2]
            candidates = candidates[2:]
            spawn_list.extend(pair)
            wheat_left -= self.WARRIOR_SPAWN_COST
        spawn_ids = {id(c) for c in spawn_list}
        keep_ids = {id(c) for c in farm_keep}

        # 3) Remaining villagers: fed healthy warriors attack, the rest farm
        cave_list = []
        farm_list = list(farm_keep)
        for c in pool:
            if id(c) in spawn_ids or id(c) in keep_ids:
                continue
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