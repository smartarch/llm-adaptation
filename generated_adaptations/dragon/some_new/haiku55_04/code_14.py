from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this (starvation at 6)
    EAT_THRESHOLD = 3
    # Villagers with steps_since_meal at or below this count as fed
    FED_MAX = 1
    # Cave: attack while steps_since_meal is at or below this
    CAVE_ATTACK_MAX = 2
    # Cave: return to the Village at or above this
    CAVE_LEAVE_AT = 3
    # Warriors at or below this HP withdraw from the Cave
    WARRIOR_MIN_HP = 2
    # Farmers at or below this HP withdraw from the Cave
    FARMER_MIN_HP = 1
    # Warriors spawned later cannot deal enough damage before the deadline
    SPAWN_LAST_STEP = 20
    MAX_WARRIORS = 30
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        num_warriors = len(environment.warriors)
        groups = {}  # id(component) -> group name; each component gets exactly one

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        for c in eaters:
            groups[id(c)] = "eat"
        wheat_left = wheat - len(eaters)

        # 2. Spawning: pairs of fed farmers yield one Warrior per 12 wheat
        fed_farmers = [c for c in components
                       if id(c) not in groups
                       and c.role == "Farmer" and c.steps_since_meal <= self.FED_MAX]
        if step <= self.SPAWN_LAST_STEP and num_warriors < self.MAX_WARRIORS:
            affordable = wheat_left // self.WARRIOR_COST
            pairs = min(len(fed_farmers) // 2, affordable,
                        (self.MAX_WARRIORS - num_warriors))
            spawn_count = pairs * 2
            for c in fed_farmers[:spawn_count]:
                groups[id(c)] = "spawn warrior"
            wheat_left -= pairs * self.WARRIOR_COST

        # 3. Everyone else: fed warriors attack, all other villagers farm
        for c in components:
            if id(c) in groups:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= self.FED_MAX:
                groups[id(c)] = "cave"
            else:
                groups[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, groups[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            weak = (c.hp <= self.WARRIOR_MIN_HP if c.role == "Warrior"
                    else c.hp <= self.FARMER_MIN_HP)
            if c.steps_since_meal >= self.CAVE_LEAVE_AT or weak:
                # Too hungry or too weak: return to the Village
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")