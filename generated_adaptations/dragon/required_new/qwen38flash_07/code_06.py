import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors_in_village = [c for c in components if c.role == "Warrior"]
        farmers_in_village = [c for c in components if c.role == "Farmer"]

        # Count warriors currently in cave (they will attack this step)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Count warriors that are about to arrive at cave (assigned to cave next step from village)
        # We don't know future assignments, so we just look at current location

        # Categorize warriors
        warriors_eat = []
        warriors_go_cave = []
        for c in warriors_in_village:
            if c.steps_since_meal >= 4:
                warriors_eat.append(c)
            elif c.steps_since_meal >= 2 and warriors_in_cave >= 2:
                # Stagger: enough already attacking, eat to offset cycle
                warriors_eat.append(c)
            else:
                warriors_go_cave.append(c)

        # Categorize farmers
        farmers_must_eat = [c for c in farmers_in_village if c.steps_since_meal >= 5]
        farmers_available = [c for c in farmers_in_village if c.steps_since_meal < 5]

        # Assign eaters first
        for c in warriors_eat:
            environment.assign_group(c, "eat")
        for c in farmers_must_eat:
            environment.assign_group(c, "eat")

        # Warriors go to cave
        for c in warriors_go_cave:
            environment.assign_group(c, "cave")

        # Will anyone attack next step? Warriors in cave attack. Warriors heading to cave arrive next step.
        total_current_attackers = warriors_in_cave
        total_future_attackers = warriors_in_cave + len(warriors_go_cave)

        # Spawning logic
        eaters_count = len(warriors_eat) + len(farmers_must_eat)
        available_wheat = wheat - eaters_count

        # Aggressively spawn warriors
        num_spawned = 0
        while len(farmers_available) >= 3 and available_wheat >= 12:
            for c in farmers_available[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_available = farmers_available[2:]
            available_wheat -= 12
            num_spawned += 1

        # If no warriors exist at all and we have 2 farmers, spawn
        if len(environment.warriors) == 0 and len(farmers_available) >= 2 and available_wheat >= 12:
            for c in farmers_available[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_available = farmers_available[2:]
            available_wheat -= 12
            num_spawned += 1

        # If no one will be attacking (no one in cave, no one heading to cave), send a farmer to prevent regen
        if total_future_attackers == 0 and len(farmers_available) > 0:
            c = farmers_available.pop(0)
            environment.assign_group(c, "cave")

        # Remaining farmers farm
        for c in farmers_available:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Leave cave when sm>=4 so they arrive at village at sm=5 and can eat (reset to 0)
            # At sm=5 in cave, leaving would make them arrive at sm=6 which is starvation
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # Always attack - prevents regeneration and deals damage
                environment.assign_group(c, "attack")