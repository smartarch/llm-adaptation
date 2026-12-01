import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        # Categorize villagers by priority
        must_eat = []
        spare_warriors = []
        spare_farmers = []

        for c in components:
            if c.steps_since_meal >= 5:
                must_eat.append(c)
            elif c.role == "Warrior":
                spare_warriors.append(c)
            else:
                spare_farmers.append(c)

        # Priority 1: Force those about to starve to eat
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Priority 2: Spawn warriors using pairs of farmers (keep at least 1 farmer farming)
        # Only spawn if we have a surplus of farmers and enough wheat
        spawn_budget = wheat - len(must_eat)  # reserve wheat for eaters
        while len(spare_farmers) >= 3 and spawn_budget >= 12:
            for c in spare_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            spare_farmers = spare_farmers[2:]
            spawn_budget -= 12

        # If very early game with no warriors yet, allow spawning even with only 2 farmers
        if not spare_warriors and not spare_farmers and len(environment.warriors) == 0:
            # Check if we missed a spawn opportunity; if 2+ farmers and wheat available, spawn
            pass  # handled above

        # Special case: if we have exactly 2 spare farmers and no warriors, spawn anyway
        if len(spare_farmers) >= 2 and len(spare_warriors) == 0 and len(environment.warriors) == 0 and spawn_budget >= 12:
            for c in spare_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            spare_farmers = spare_farmers[2:]
            spawn_budget -= 12

        # Priority 3: Send all spare warriors to the Cave to attack
        for c in spare_warriors:
            environment.assign_group(c, "cave")

        # Priority 4: Remaining farmers stay and farm
        for c in spare_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # If they will starve soon (including travel time), send them back to village
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # Always attack - dragon regens 5 HP when not attacked
                environment.assign_group(c, "attack")