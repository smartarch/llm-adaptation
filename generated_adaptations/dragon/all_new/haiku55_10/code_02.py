from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors do most of the damage in the Cave. Villagers rotate between the
    Village (eat / farm / spawn) and the Cave (attack) so that nobody reaches
    the 6-step starvation limit. Farmers join the attack only in the endgame.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat when this many steps have passed since last meal
    RETURN_THRESHOLD_CAVE = 3     # leave the cave to eat when this hungry
    SPAWN_MAX_STEP = 20           # spawning only pays off early enough
    SPAWN_MIN_DRAGON_HP = 20      # no new recruits when the dragon is nearly dead
    FARMER_ENDGAME_DRAGON_HP = 15 # farmers join the attack when the dragon is this weak
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_WHEAT = 2             # keep a small reserve for meals

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        available = wheat

        to_eat, to_cave, to_spawn, to_farm = [], [], [], []

        # 1) Feed the hungry first, most hungry first.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        hungry_ids = set(id(c) for c in hungry)
        for c in hungry:
            if available >= 1:
                to_eat.append(c)
                available -= 1
            else:
                to_farm.append(c)  # no food available; keep farming to produce wheat

        rest = [c for c in components if id(c) not in hungry_ids]

        # 2) Send fed warriors (and endgame farmers) to attack.
        endgame = dragon_hp <= self.FARMER_ENDGAME_DRAGON_HP and available >= 10
        attackers_pool = []
        for c in rest:
            if c.steps_since_meal <= 1 and c.hp >= 2:
                if c.role == "Warrior":
                    to_cave.append(c)
                elif endgame:
                    to_cave.append(c)
                else:
                    attackers_pool.append(c)
            else:
                attackers_pool.append(c)

        # 3) Spawn a new warrior from two idle farmers if worthwhile.
        remaining = attackers_pool
        if (step < self.SPAWN_MAX_STEP
                and dragon_hp > self.SPAWN_MIN_DRAGON_HP
                and available >= self.WARRIOR_SPAWN_WHEAT + self.RESERVE_WHEAT):
            spawn_candidates = [c for c in remaining
                                if c.role == "Farmer" and c.steps_since_meal <= 1]
            if len(spawn_candidates) >= 2:
                to_spawn = spawn_candidates[:2]
                available -= self.WARRIOR_SPAWN_WHEAT
                remaining = [c for c in remaining if c not in to_spawn]

        # 4) Everyone else farms.
        to_farm.extend(remaining)

        for c in to_eat:
            environment.assign_group(c, "eat")
        for c in to_cave:
            environment.assign_group(c, "cave")
        for c in to_spawn:
            environment.assign_group(c, "spawn warrior")
        for c in to_farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                # Too hungry: go back to eat before starving.
                environment.assign_group(c, "village")
            elif c.role == "Farmer" and c.hp <= 1:
                # Fragile farmer: retreat rather than risk death.
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")