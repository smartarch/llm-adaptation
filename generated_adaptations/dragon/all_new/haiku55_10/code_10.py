from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors-only damage with a simple feeding cycle. Farmers stay in the
    Village, produce wheat, and spawn new warriors from idle pairs whenever
    wheat allows. Warriors attack in the Cave and return to eat after 4 steps
    of hunger, well before the 6-step starvation limit.
    """

    VILLAGE_EAT_STEPS = 3      # village: eat once this hungry
    CAVE_RETURN_STEPS = 4      # cave: go home to eat once this hungry
    SPAWN_MAX_STEPS = 2        # farmers fed this recently may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_PER_CAVE = 1       # wheat kept back for each warrior in the Cave

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        cave_count = sum(1 for w in environment.warriors if w.location == "Cave")
        reserve = cave_count + 1  # food for warriors in the cave plus one spare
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

        # 2) Spawn warriors from pairs of idle farmers while wheat allows.
        spawn_pool = [c for c in free
                      if c.role == "Farmer" and c.hp >= 2
                      and c.steps_since_meal <= self.SPAWN_MAX_STEPS]
        while len(spawn_pool) >= 2 and wheat >= self.WARRIOR_SPAWN_WHEAT + reserve:
            pair = spawn_pool[:2]
            spawn_pool = spawn_pool[2:]
            for c in pair:
                assign(c, "spawn warrior")
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Warriors go to the Cave to attack.
        # 4) Everyone else (farmers) farms.
        for c in free:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                assign(c, "cave")
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.CAVE_RETURN_STEPS:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")