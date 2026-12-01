from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Staggered warrior rotation.

    - Village: feed villagers that have gone 2 steps without food, spawn
      warriors early (each one adds 3 damage per step), send fed warriors to
      the Cave, and keep farmers farming unless the Dragon is nearly dead.
    - Cave: attack until a villager has gone 4 steps without food, then return
      to the Village. Always keep at least one attacker in the Cave so the
      Dragon never regenerates on a step with no attack.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 4     # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1    # village: warrior may go to cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SPAWN_WHEAT = 10
    FINISH_DRAGON_HP = 15      # farmers join the attack only when the Dragon is this low
    FARMER_MIN_HP_FOR_CAVE = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        assigned = set()

        # 1) Eat: villagers close to starving must eat now.
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                wheat -= 1  # each meal consumes 1 wheat

        remaining = [c for c in components if id(c) not in assigned]

        # 2) Spawn a warrior early if affordable (two farmers, 12 wheat).
        free_farmers = [c for c in remaining if c.role == "Farmer"]
        if wheat >= self.WARRIOR_SPAWN_WHEAT and len(free_farmers) >= 2:
            for c in free_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))
            wheat -= self.WARRIOR_SPAWN_WHEAT

        remaining = [c for c in components if id(c) not in assigned]

        # 3) Fed warriors go to the Cave to attack.
        for c in remaining:
            if c.role == "Warrior" and c.steps_since_meal <= self.WARRIOR_READY_STEPS:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

        remaining = [c for c in components if id(c) not in assigned]

        # 4) Farmers join the final attack only when the Dragon is nearly dead.
        for c in remaining:
            if (c.role == "Farmer"
                    and dragon_hp <= self.FINISH_DRAGON_HP
                    and c.hp >= self.FARMER_MIN_HP_FOR_CAVE
                    and c.steps_since_meal <= self.WARRIOR_READY_STEPS):
                environment.assign_group(c, "cave")
                assigned.add(id(c))

        # 5) Everyone else works the farm.
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        retreat = set()

        # Decide who must leave.
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                retreat.add(id(c))
            elif c.role == "Farmer" and c.hp <= 1:
                retreat.add(id(c))

        # Keep the Cave occupied so the Dragon cannot regenerate.
        stayers = [c for c in components if id(c) not in retreat]
        if not stayers and components:
            # Everyone would leave: keep the freshest one (lowest steps_since_meal).
            keep = min(components, key=lambda c: c.steps_since_meal)
            retreat.discard(id(keep))

        for c in components:
            if id(c) in retreat:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")