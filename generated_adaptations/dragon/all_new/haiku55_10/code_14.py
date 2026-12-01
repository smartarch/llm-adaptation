from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Grows the warrior army as early as possible and keeps warriors attacking
    for longer stretches. Farmers stay in the Village, produce wheat, and spawn
    new warriors from idle pairs whenever wheat allows. Warriors return to the
    Village to eat only after 5 steps of hunger, which reduces idle time in the
    Cave while still feeding them on arrival.
    """

    VILLAGE_EAT_STEPS = 3      # village: eat once this hungry
    CAVE_RETURN_STEPS = 5      # cave: go home to eat once this hungry
    SPAWN_MAX_STEPS = 2        # farmers fed this recently may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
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

        # 2) Spawn warriors from pairs of idle farmers as long as wheat covers them.
        spawn_pool = [c for c in free
                      if c.role == "Farmer" and c.hp >= 2
                      and c.steps_since_meal <= self.SPAWN_MAX_STEPS]
        while len(spawn_pool) >= 2 and wheat >= self.WARRIOR_SPAWN_WHEAT:
            pair = spawn_pool[:2]
            spawn_pool = spawn_pool[2:]
            for c in pair:
                assign(c, "spawn warrior")
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Warriors attack from the Cave. 4) Everyone else farms.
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