from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when this many steps have passed without a meal
    VILLAGE_EAT_THRESHOLD = 2
    # Cave: leave to eat when this many steps have passed without a meal
    CAVE_LEAVE_THRESHOLD = 3
    WARRIOR_COST = 12
    # Stop spawning late in the game (too little time left to benefit)
    LAST_SPAWN_STEP = 25

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        remaining = list(components)

        # 1. Feed hungry villagers (highest priority, avoids starvation)
        eaters = [c for c in remaining if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD]
        for c in eaters:
            environment.assign_group(c, "eat")
            remaining.remove(c)
        wheat_budget = wheat - len(eaters)

        # 2. Send fit, recently fed villagers to the Cave to attack
        to_cave = []
        if dragon_alive:
            warriors_exist = len(environment.warriors) > 0
            for c in remaining:
                if c.role == "Warrior" and c.steps_since_meal <= 1 and c.hp >= 2:
                    to_cave.append(c)
            if not warriors_exist:
                # Only farmers available: they are the only attackers
                for c in remaining:
                    if c.role == "Farmer" and c.steps_since_meal <= 1 and c.hp >= 2:
                        to_cave.append(c)
        for c in to_cave:
            environment.assign_group(c, "cave")
            remaining.remove(c)

        # 3. Spawn a warrior from two idle farmers if affordable
        if dragon_alive and step < self.LAST_SPAWN_STEP and wheat_budget >= self.WARRIOR_COST:
            idle_farmers = [c for c in remaining if c.role == "Farmer"]
            if len(idle_farmers) >= 2:
                for c in idle_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                    remaining.remove(c)
                wheat_budget -= self.WARRIOR_COST

        # 4. Everyone else works the farm
        for c in remaining:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0

        for c in components:
            # Dragon dead: game is over, just hold position
            if not dragon_alive:
                environment.assign_group(c, "cave")
                continue

            # Starving or about to starve: go back to eat
            if c.steps_since_meal >= self.CAVE_LEAVE_THRESHOLD or c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # Otherwise attack (warriors and, if needed, farmers)
            if c.role == "Warrior" or c.hp >= 2:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")