from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-damage strategy.
    - Village: feed hungry villagers first, keep up to two farmers on the farm
      while wheat is scarce, spawn warriors from idle villagers whenever wheat
      allows, and send the rest to the Cave.
    - Cave: attack while the villager is safely fed; recall at steps_since_meal >= 4.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat when this many steps without food
    RECALL_THRESHOLD_CAVE = 4   # return to village at this many steps without food
    WARRIOR_COST = 12
    WHEAT_RESERVE = 1           # keep a little wheat for feeding
    SPAWN_CUTOFF_STEP = 24
    MAX_FARMERS_ON_FARM = 2
    FARM_WHEAT_TARGET = 12      # keep farming while wheat is below this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, spawn, cave, farm = [], [], [], []
        budget = wheat

        # 1. Feed the hungry first (most starved first). Eating consumes 1 wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1:
                eat.append(c)
                budget -= 1
            else:
                farm.append(c)  # cannot eat this step

        assigned = set(id(c) for c in eat + farm)
        idle = [c for c in components if id(c) not in assigned]

        # 2. Spawn warriors from idle villagers while the fight is on.
        #    Farmers are used as spawn material; warriors keep fighting.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and step < self.SPAWN_CUTOFF_STEP:
            while (
                len(idle) >= 2
                and budget - self.WARRIOR_COST >= self.WHEAT_RESERVE
            ):
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 3. Economy: keep up to two farmers farming while wheat is scarce.
        farmers_on_farm = 0
        for c in idle:
            if (
                dragon_alive
                and c.role == "Farmer"
                and budget < self.FARM_WHEAT_TARGET
                and farmers_on_farm < self.MAX_FARMERS_ON_FARM
            ):
                farm.append(c)
                farmers_on_farm += 1
            elif not dragon_alive:
                farm.append(c)
            else:
                cave.append(c)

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
            if c.steps_since_meal >= self.RECALL_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")