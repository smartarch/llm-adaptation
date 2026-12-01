from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Attack-every-step strategy with food rotation.
    - Cave: attack every step; recall villagers to the Village when they are
      about to starve (steps_since_meal >= 3) so they always eat in time.
    - Village: feed villagers that are due for a meal, spawn warriors when
      wheat allows, and send the remaining healthy villagers to the Cave.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat when this many steps without food
    RECALL_THRESHOLD_CAVE = 3   # leave the cave when this many steps without food
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 22      # no new spawns this late in the 30-step game
    MIN_WHEAT_RESERVE = 2       # keep some wheat for feeding

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, spawn, cave, farm = [], [], [], []

        # 1. Feed villagers that are due for a meal (eating consumes 1 wheat).
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE]
        fed_budget = wheat
        for c in hungry:
            if fed_budget >= 1:
                eat.append(c)
                fed_budget -= 1
            else:
                farm.append(c)  # cannot eat, nothing else to do

        remaining = [c for c in components if c not in hungry]

        # 2. Spawn warriors (two villagers + 12 wheat each) while the fight is still on.
        can_spawn = (
            dragon_alive
            and step < self.SPAWN_CUTOFF_STEP
            and fed_budget - self.MIN_WHEAT_RESERVE >= self.WARRIOR_COST
            and len(remaining) >= 2
        )
        if can_spawn:
            spawn = remaining[:2]
            remaining = remaining[2:]

        # 3. Healthy villagers attack; keep some on the farm if food is scarce.
        for c in remaining:
            if not dragon_alive:
                farm.append(c)
            elif fed_budget < self.MIN_WHEAT_RESERVE and c.role == "Farmer" and wheat < 3:
                farm.append(c)  # farmers help restore the wheat supply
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