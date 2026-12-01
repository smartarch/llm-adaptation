from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat once a villager has gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 4
    # Cave: return home at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 4
    # Steps without food at which a villager is counted as needing a meal soon
    DEMAND_THRESHOLD = 3
    # Warriors may leave for the Cave at this many steps or fewer without food
    SORTIE_MAX_HUNGER = 1
    # Farmers join the attack only when wheat is this plentiful
    RICH_WHEAT = 24
    # Last step at which a new warrior is spawned
    LAST_SPAWN_STEP = 18
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _demand(self, village_comps, cave_comps, decision):
        # Villagers who will need a meal within about a step and are not eating now
        count = 0
        for i, c in enumerate(village_comps):
            if decision[i] != "eat" and c.steps_since_meal >= self.DEMAND_THRESHOLD:
                count += 1
        for c in cave_comps:
            if c.steps_since_meal >= self.DEMAND_THRESHOLD:
                count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        n = len(comps)
        decision = [None] * n

        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        cave_comps = [c for c in list(environment.warriors) + list(environment.farmers)
                      if c.location == "Cave"]

        # 1. Feed first: most-starved villagers, limited by the wheat on hand
        budget = wheat
        for i in sorted(range(n), key=lambda i: -comps[i].steps_since_meal):
            if comps[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and budget >= 1:
                decision[i] = "eat"
                budget -= 1

        # 2. Spawn a warrior from two idle farmers if the wheat left covers next step's meals
        if dragon_alive and step <= self.LAST_SPAWN_STEP:
            spawners = [i for i in range(n)
                        if decision[i] is None and comps[i].role == "Farmer"]
            if len(spawners) >= 2:
                demand = self._demand(comps, cave_comps, decision)
                if budget - self.WARRIOR_COST >= demand:
                    decision[spawners[0]] = "spawn warrior"
                    decision[spawners[1]] = "spawn warrior"
                    budget -= self.WARRIOR_COST

        # 3. Sorties: fresh warriors go to the Cave while the wheat gate allows
        if dragon_alive:
            candidates = [i for i in range(n)
                          if decision[i] is None
                          and comps[i].steps_since_meal <= self.SORTIE_MAX_HUNGER
                          and comps[i].role == "Warrior"]
            for i in candidates:
                demand = self._demand(comps, cave_comps, decision)
                if budget >= demand:
                    decision[i] = "cave"

            # Fresh farmers join only when wheat is plentiful
            if budget >= self.RICH_WHEAT:
                for i in range(n):
                    if decision[i] is None and comps[i].steps_since_meal <= self.SORTIE_MAX_HUNGER:
                        demand = self._demand(comps, cave_comps, decision)
                        if budget >= demand + self.RICH_WHEAT // 2:
                            decision[i] = "cave"

        # 4. Everyone else works the farm (produces the wheat)
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i, c in enumerate(comps):
            environment.assign_group(c, decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0

        for c in components:
            # Hungry: go home to eat
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            # Dragon dead: the game is over, hold position
            elif not dragon_alive:
                environment.assign_group(c, "cave")
            # Otherwise attack
            else:
                environment.assign_group(c, "attack")