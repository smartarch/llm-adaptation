from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first, then continuous attack.
    - Village: feed by urgency, reserve wheat for next step's meals, spawn
      warriors whenever affordable (farmers used as spawn material), keep up
      to four farmers farming while wheat is low, send the rest to the Cave.
    - Cave: attack every step while fed; return to the village at 4 steps
      without food so nobody starves.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat in the village at this many steps without food
    MUST_EAT_STEPS = 5          # must eat now at this point (starvation at 6)
    RECALL_THRESHOLD_CAVE = 4   # return to village at this many steps without food
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 22      # later warriors cannot pay back in time
    MAX_FARMERS_ON_FARM = 4
    WHEAT_TARGET = 14           # keep farming while wheat is below this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _population(self, environment):
        return list(environment.warriors) + list(environment.farmers)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, spawn, cave, farm = [], [], [], []
        budget = wheat

        # 1. Eat: most urgent first. Eating consumes 1 wheat each.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1 or c.steps_since_meal >= self.MUST_EAT_STEPS:
                eat.append(c)
                budget -= 1
        eat_ids = set(id(c) for c in eat)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2. Reserve wheat for villagers who will need a meal next step.
        reserve = 0
        for c in self._population(environment):
            if id(c) in eat_ids:
                continue
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE - 1:
                reserve += 1

        # 3. Spawn warriors whenever affordable while the Dragon is alive.
        #    Farmers are used as spawn material so warriors keep attacking.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and step < self.SPAWN_CUTOFF_STEP:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 4. Economy: farmers keep farming while wheat is low.
        farmers_on_farm = 0
        for c in idle:
            if not dragon_alive:
                farm.append(c)
            elif (
                c.role == "Farmer"
                and budget < self.WHEAT_TARGET
                and farmers_on_farm < self.MAX_FARMERS_ON_FARM
            ):
                farm.append(c)
                farmers_on_farm += 1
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