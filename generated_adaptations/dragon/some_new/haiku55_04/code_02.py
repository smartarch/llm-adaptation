from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager that has not eaten for this many steps must eat now
    EAT_THRESHOLD = 3
    # A villager may stay in the Cave and attack only while steps_since_meal <= this
    CAVE_MAX_SINCE_MEAL = 2
    # Cap on the total number of warriors we try to maintain
    MAX_WARRIORS = 10
    # Minimum number of fed farmers that must remain on the farm after spawning
    MIN_FARMERS_FOR_SPAWN = 3
    # Farmers attack only when they have more HP than this
    FARMER_MIN_HP_TO_ATTACK = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)

        # 1. Feeding: the most starved villagers eat first, limited by available wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        eating_ids = {id(c) for c in eating}
        for c in eating:
            environment.assign_group(c, "eat")
        wheat_left = wheat - len(eating)

        fed = [c for c in components if id(c) not in eating_ids]

        # 2. Spawning: create a new Warrior from two fed Farmers if affordable
        spawn_ids = set()
        fed_farmers = [c for c in fed if c.role == "Farmer"]
        num_warriors = len(environment.warriors)
        if (wheat_left >= 12
                and len(fed_farmers) >= self.MIN_FARMERS_FOR_SPAWN
                and num_warriors < self.MAX_WARRIORS):
            spawners = fed_farmers[:2]
            for c in spawners:
                environment.assign_group(c, "spawn warrior")
                spawn_ids.add(id(c))
            wheat_left -= 12

        # 3. Remaining villagers: recently fed warriors go hunting, the rest farm
        for c in fed:
            if id(c) in spawn_ids:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= self.CAVE_MAX_SINCE_MEAL:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        has_fed_warrior = any(
            c.role == "Warrior" and c.steps_since_meal <= self.CAVE_MAX_SINCE_MEAL
            for c in components
        )
        for c in components:
            fed = c.steps_since_meal <= self.CAVE_MAX_SINCE_MEAL
            if c.role == "Warrior":
                if fed:
                    environment.assign_group(c, "attack")
                else:
                    # Starving soon: return to the Village to eat
                    environment.assign_group(c, "village")
            else:
                # Farmers only join the fight if no fed warrior is present
                # and they are healthy enough to survive the Dragon's counterattacks
                if (not has_fed_warrior and fed
                        and c.hp > self.FARMER_MIN_HP_TO_ATTACK):
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")