import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        # Count attackers in cave this step (sm < 4 → they'll attack)
        cave_attackers = 0
        # Count cave dwellers who will need to eat within next 1-2 steps
        # sm=3: will attack this step (sm→4), must leave next step, eat step after
        # sm=4: leaves this step, arrives village sm=5 next step, eats step after
        future_eaters = 0
        for c in environment.warriors + environment.farmers:
            if c.location == "Cave":
                if c.steps_since_meal < 4:
                    cave_attackers += 1
                if c.steps_since_meal >= 3:
                    future_eaters += 1

        # Warriors: sm≤1 → cave (best DPS), sm≥2 → eat
        warriors_eat = [w for w in warriors if w.steps_since_meal >= 2]
        warriors_cave = [w for w in warriors if w.steps_since_meal < 2]

        # Farmers: sm≥4 → eat, else available
        farmers_eat = [f for f in farmers if f.steps_since_meal >= 4]
        farmers_free = [f for f in farmers if f.steps_since_meal < 4]

        # Sort eaters by urgency
        all_eaters = sorted(warriors_eat + farmers_eat,
                            key=lambda c: -c.steps_since_meal)

        # Reserve wheat for future eaters (1 each)
        reserve = future_eaters
        # Assign eaters from current wheat
        wheat_left = wheat
        eat_assigned = []
        could_not_eat = []
        for c in all_eaters:
            if wheat_left >= 1:
                eat_assigned.append(c)
                wheat_left -= 1
            else:
                could_not_eat.append(c)

        for c in eat_assigned:
            environment.assign_group(c, "eat")

        # Couldn't eat → farm desperately
        for c in could_not_eat:
            environment.assign_group(c, "farm")

        # Warriors to cave
        for w in warriors_cave:
            environment.assign_group(w, "cave")

        # Spawning: only with truly excess wheat (above reserve)
        excess_wheat = wheat_left - reserve
        # Allow spawning when 2+ farmers available and excess wheat >= 12
        # But always keep at least 1 farmer if any remain for farming
        while len(farmers_free) >= 3 and excess_wheat >= 12:
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            excess_wheat -= 12
            wheat_left -= 12
        # Special: if we have very few warriors (critical early game), be more aggressive
        total_warriors = sum(1 for w in environment.warriors) + len(warriors)
        if len(farmers_free) >= 2 and excess_wheat >= 12 and total_warriors < 3:
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            excess_wheat -= 12
            wheat_left -= 12

        # Emergency attacker: if no attackers in cave and no warriors sent to cave
        # send a well-fed farmer to prevent regen gap
        if cave_attackers == 0 and len(warriors_cave) == 0 and len(farmers_free) > 0:
            farmers_free.sort(key=lambda f: f.steps_since_meal)
            if farmers_free[0].steps_since_meal <= 1:
                environment.assign_group(farmers_free[0], "cave")
                farmers_free = farmers_free[1:]

        # Remaining farmers farm
        for f in farmers_free:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                # Leave now: arrive village sm=5, eat → sm=0. Safe.
                # If waited, sm=5 attack → sm=6 = starve. Bad.
                environment.assign_group(c, "village")
            else:
                # Attack: deals damage AND prevents 5 HP regen
                environment.assign_group(c, "attack")