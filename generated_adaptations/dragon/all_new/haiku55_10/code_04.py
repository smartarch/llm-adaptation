from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Keeps as many warriors as possible attacking every step, since the Dragon
    regenerates 5 HP per step when not attacked. Villagers return to the Village
    to eat before they can starve, and idle farmers spawn new villagers when
    wheat allows.
    """

    EAT_THRESHOLD = 3          # eat in the village once this many steps passed without food
    RETURN_THRESHOLD = 3       # leave the cave to eat at this hunger level
    MAX_POPULATION = 8         # stop spawning beyond this population
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SPAWN_WHEAT = 10

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_total = len(environment.warriors) + len(environment.farmers)
        reserve = n_total  # one meal per villager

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
                assign(c, "farm")  # nothing to eat; keep producing wheat

        free = [c for c in components if id(c) not in assigned]

        # 2) Warriors go to the Cave to deal damage.
        warriors = [c for c in free if c.role == "Warrior"]
        farmers = [c for c in free if c.role != "Warrior"]
        for c in warriors:
            assign(c, "cave")

        # 3) Spawn from two idle farmers if affordable (one pair per step).
        spawn_pool = [c for c in farmers if c.steps_since_meal <= 1 and c.hp >= 2]
        spawned = False
        if len(spawn_pool) >= 2 and n_total < self.MAX_POPULATION:
            pair = spawn_pool[:2]
            if wheat >= self.WARRIOR_SPAWN_WHEAT + reserve:
                for c in pair:
                    assign(c, "spawn warrior")
                wheat -= self.WARRIOR_SPAWN_WHEAT
                spawned = True
            elif wheat >= self.FARMER_SPAWN_WHEAT + reserve:
                for c in pair:
                    assign(c, "spawn farmer")
                wheat -= self.FARMER_SPAWN_WHEAT
                spawned = True

        # 4) Remaining farmers farm, unless no warriors are left to fight.
        no_warriors = len(environment.warriors) == 0
        for c in farmers:
            if id(c) in assigned:
                continue
            if no_warriors and c.hp >= 2:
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