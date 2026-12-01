from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes damage early: spawn warriors from idle farmer pairs as soon as
    wheat allows, keep warriors attacking every step, and rotate them back to
    the Village to eat before they can starve. Farmers join the attack in the
    endgame when wheat is plentiful.
    """

    CAVE_RETURN_STEPS = 4      # leave the Cave to eat once this hungry (limit is 6)
    VILLAGE_EAT_STEPS = 3      # eat in the Village once this hungry
    SPAWN_IDLE_STEPS = 2       # farmers this recently fed may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_WHEAT = 2
    MAX_POPULATION = 15
    ENDGAME_STEP = 10
    ENDGAME_MIN_WHEAT = 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_total = len(environment.warriors) + len(environment.farmers)
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

        # 1) Feed the hungry, most hungry first.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.VILLAGE_EAT_STEPS],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if wheat >= 1:
                assign(c, "eat")
                wheat -= 1
            else:
                assign(c, "farm")

        free = [c for c in components if id(c) not in assigned]

        # 2) Spawn warriors from pairs of idle farmers, as many as wheat allows.
        spawn_pool = [c for c in free
                      if c.role == "Farmer" and c.hp >= 2
                      and c.steps_since_meal <= self.SPAWN_IDLE_STEPS]
        while (len(spawn_pool) >= 2
               and wheat >= self.WARRIOR_SPAWN_WHEAT + self.RESERVE_WHEAT
               and n_total < self.MAX_POPULATION):
            pair = spawn_pool[:2]
            spawn_pool = spawn_pool[2:]
            for c in pair:
                assign(c, "spawn warrior")
            wheat -= self.WARRIOR_SPAWN_WHEAT
            n_total += 1

        # 3) Every remaining warrior attacks from the Cave.
        for c in free:
            if id(c) not in assigned and c.role == "Warrior":
                assign(c, "cave")

        # 4) Remaining farmers: join the attack in the endgame, otherwise farm.
        endgame = step >= self.ENDGAME_STEP and wheat >= self.ENDGAME_MIN_WHEAT
        for c in free:
            if id(c) in assigned:
                continue
            if endgame and c.hp >= 2:
                assign(c, "cave")
                wheat -= 0  # attacking farmers still need meals, handled by the cave return rule
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN_STEPS:
                environment.assign_group(c, "village")
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")