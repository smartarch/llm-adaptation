from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this value (starvation at 6)
    EAT_THRESHOLD = 3
    # Villagers with steps_since_meal at or below this count as fed
    FED_MAX = 2
    # Cave: attack while steps_since_meal is at or below this value
    CAVE_ATTACK_MAX = 3
    # Cave: return to the Village at or above this value
    CAVE_LEAVE_AT = 4
    # Spawning only helps if the Warrior can deal damage before the deadline
    SPAWN_LAST_STEP = 25
    MAX_WARRIORS = 20
    WARRIOR_COST = 12
    # Farmers at or below this HP do not attack
    FARMER_MIN_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        num_warriors = len(environment.warriors)
        groups = {}  # maps id(component) -> group name; each component gets exactly one

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        for c in eaters:
            groups[id(c)] = "eat"
        wheat_left = wheat - len(eaters)

        remaining = [c for c in components if id(c) not in groups]

        # 2. Spawning: two fed farmers become a new Warrior when affordable
        fed_farmers = [c for c in remaining
                       if c.role == "Farmer" and c.steps_since_meal <= self.FED_MAX]
        can_spawn = (step <= self.SPAWN_LAST_STEP
                     and num_warriors < self.MAX_WARRIORS
                     and wheat_left >= self.WARRIOR_COST
                     and len(fed_farmers) >= 2)
        # Keep at least one farmer on the farm unless there are no Warriors yet
        if can_spawn and len(fed_farmers) - 2 < 1 and num_warriors > 0:
            can_spawn = False
        if can_spawn:
            for c in fed_farmers[:2]:
                groups[id(c)] = "spawn warrior"
            wheat_left -= self.WARRIOR_COST

        # 3. Everyone else: fed villagers go to the Cave, one farmer stays on the farm
        rest = [c for c in remaining if id(c) not in groups]
        farm_kept = any(c.role == "Farmer" for c in rest) and not any(
            c.role == "Farmer" and c.steps_since_meal <= self.FED_MAX
            and c.hp > self.FARMER_MIN_HP for c in rest
        )
        for c in rest:
            if c.steps_since_meal > self.FED_MAX:
                groups[id(c)] = "farm"
            elif c.role == "Warrior":
                groups[id(c)] = "cave"
            elif c.hp <= self.FARMER_MIN_HP:
                groups[id(c)] = "farm"
            elif not farm_kept:
                groups[id(c)] = "farm"
                farm_kept = True
            else:
                groups[id(c)] = "cave"

        # Each component is assigned exactly once
        for c in components:
            environment.assign_group(c, groups[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_LEAVE_AT or (
                    c.role == "Farmer" and c.hp <= self.FARMER_MIN_HP):
                # Too hungry or too weak: return to the Village
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")