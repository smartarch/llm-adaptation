import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        # Count who will attack in cave this step
        cave_attackers = 0
        for c in environment.warriors + environment.farmers:
            if c.location == "Cave" and c.steps_since_meal < 4:
                cave_attackers += 1

        # Warriors: eat if sm>=3 (going to cave at sm>=3 wastes the trip)
        warriors_eat = [w for w in warriors if w.steps_since_meal >= 3]
        warriors_cave = [w for w in warriors if w.steps_since_meal < 3]

        # Farmers: eat if sm>=4 (critical: one more step risks starvation)
        farmers_eat = [f for f in farmers if f.steps_since_meal >= 4]
        farmers_free = [f for f in farmers if f.steps_since_meal < 4]

        # Sort eaters by urgency (highest sm first = most urgent)
        all_eaters = sorted(warriors_eat + farmers_eat,
                            key=lambda c: -c.steps_since_meal)

        # Assign eaters, checking wheat availability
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

        # Warriors that couldn't eat: send to farm (produce wheat desperately)
        for c in could_not_eat:
            environment.assign_group(c, "farm")

        # Send warriors to cave
        for w in warriors_cave:
            environment.assign_group(w, "cave")

        # Aggressive spawning: as long as 2+ farmers available and wheat >= 12
        # Don't require keeping farmers for farming - warriors deal 3 dmg vs 5 wheat
        # Each warrior is worth more than a farmer in the long run
        total_warriors = len(environment.warriors)
        while len(farmers_free) >= 2 and wheat_left >= 12:
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            wheat_left -= 12

        # Emergency attacker: if nobody will attack this step, send a farmer
        # Farmer at sm<=1: travels sm=1, attacks sm=2,3, leaves sm=3, arrives village sm=4, eats. Safe.
        if cave_attackers == 0 and len(warriors_cave) == 0 and len(farmers_free) > 0:
            safe_farmers = sorted(farmers_free, key=lambda f: f.steps_since_meal)
            if safe_farmers and safe_farmers[0].steps_since_meal <= 1:
                environment.assign_group(safe_farmers[0], "cave")
                farmers_free = [f for f in farmers_free if f is not safe_farmers[0]]

        # Remaining farmers produce wheat
        for f in farmers_free:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                # Must leave now: arrives village at sm=5, eats next step. Safe.
                # If waited to sm=5, arrives village sm=6 = starved!
                environment.assign_group(c, "village")
            else:
                # Attack: deals damage AND prevents dragon regen (saves 5 HP/step)
                environment.assign_group(c, "attack")