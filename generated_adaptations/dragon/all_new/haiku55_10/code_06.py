from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes early damage: spawn warriors from idle farmer pairs as soon as
    wheat allows, send every non-hungry warrior to attack, and keep villagers
    fed before they reach the 6-step starvation limit.
    """

    EAT_THRESHOLD = 3          # village: eat once this many steps have passed without food
    RETURN_THRESHOLD = 3       # cave: go back to eat at this hunger level
    SPAWN_IDLE_STEPS = 2       # farmers this recently fed may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_WHEAT = 2          # small wheat reserve kept for meals
    MAX_POPULATION = 15

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_total = len(environment.warriors) + len(environment.farmers)
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

        # 1) Feed the hungry, most hungry first.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD],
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

        # 3) Every remaining warrior goes to the Cave to attack.
        # 4) Every remaining farmer farms to produce wheat.
        for c in free:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                assign(c, "cave")
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD:
                environment.assign_group(c, "village")
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")