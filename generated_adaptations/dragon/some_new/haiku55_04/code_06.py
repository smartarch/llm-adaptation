from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this value (starvation at 6)
    EAT_THRESHOLD = 3
    # Village: villagers with steps_since_meal at or below this may go to the Cave
    CAVE_ENTRY_MAX = 2
    # Cave: attack while steps_since_meal is at or below this value
    CAVE_ATTACK_MAX = 3
    # Cave: return to the Village at or above this value
    CAVE_LEAVE_AT = 4
    # Spawning is only worthwhile early enough to deal damage before the deadline
    SPAWN_LAST_STEP = 25
    MAX_WARRIORS = 20
    WARRIOR_COST = 12
    # Farmers in the Cave retreat at or below this HP
    FARMER_MIN_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        num_warriors = len(environment.warriors)

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        eater_ids = {id(c) for c in eaters}
        for c in eaters:
            environment.assign_group(c, "eat")
        wheat_left = wheat - len(eaters)

        remaining = [c for c in components if id(c) not in eater_ids]

        # 2. Spawning: two fed farmers become a new Warrior when affordable
        spawn_ids = set()
        fed_farmers = [c for c in remaining
                       if c.role == "Farmer" and c.steps_since_meal <= self.CAVE_ENTRY_MAX]
        if (step <= self.SPAWN_LAST_STEP
                and num_warriors < self.MAX_WARRIORS
                and wheat_left >= self.WARRIOR_COST
                and len(fed_farmers) >= 2):
            spawners = fed_farmers[:2]
            for c in spawners:
                environment.assign_group(c, "spawn warrior")
                spawn_ids.add(id(c))
            wheat_left -= self.WARRIOR_COST

        # 3. Everyone else: fed villagers attack, except one farmer kept for wheat
        farm_reserve_used = False
        rest = [c for c in remaining if id(c) not in spawn_ids]
        # Keep one farmer on the farm (prefer a farmer that is not fed or not healthy)
        for c in rest:
            if c.role == "Farmer" and not farm_reserve_used:
                environment.assign_group(c, "farm")
                farm_reserve_used = True

        for c in rest:
            if id(c) in spawn_ids:
                continue
            if c.role == "Farmer" and environment and getattr(c, "_assigned", False):
                continue
            if c.steps_since_meal > self.CAVE_ENTRY_MAX:
                environment.assign_group(c, "farm" if c.role == "Farmer" else "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "cave")
            elif c.hp > self.FARMER_MIN_HP:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_LEAVE_AT or c.hp <= self.FARMER_MIN_HP:
                # Too hungry or too weak: return to the Village
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")