import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors do the fighting in the Cave, farmers stay in the Village to
    produce wheat, and every villager eats on a short cycle so nobody starves.
    Spare wheat is used to spawn additional warriors (the main damage source).
    """

    EAT_VILLAGE_THRESHOLD = 2   # village villagers eat once they are this hungry
    RETURN_CAVE_THRESHOLD = 3   # cave villagers go home to eat at this hunger level
    ATTACK_MAX_HUNGER = 2       # warriors go to the cave only if they ate recently
    WARRIOR_SPAWN_COST = 12
    MAX_WARRIORS = 12
    MIN_CAVE_HP = 2             # warriors at or below this HP stay home

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        n_warriors_total = len(environment.warriors)

        eating = []
        free = []  # villagers not eating this step
        for c in components:
            if c.steps_since_meal >= self.EAT_VILLAGE_THRESHOLD:
                eating.append(c)
            else:
                free.append(c)

        # Wheat left after this step's meals (each meal costs 1 wheat).
        available_wheat = wheat - len(eating)

        spawn = []
        # Spawn a warrior if affordable and possible.
        if available_wheat >= self.WARRIOR_SPAWN_COST and n_warriors_total < self.MAX_WARRIORS:
            free_farmers = [c for c in free if c.role == "Farmer"]
            if len(free_farmers) >= 2:
                spawn = free_farmers[:2]
            else:
                free_warriors = [c for c in free if c.role == "Warrior" and c.hp > self.MIN_CAVE_HP]
                # Only use warriors for spawning if there is no other option and
                # we are not already fielding a large attack force.
                if len(free_warriors) >= 2 and not dragon_alive is False:
                    spawn = free_warriors[:2]

        spawn_ids = set(id(c) for c in spawn)

        cave_candidates = []
        farm = []
        for c in free:
            if id(c) in spawn_ids:
                continue
            if (c.role == "Warrior" and dragon_alive
                    and c.hp > self.MIN_CAVE_HP
                    and c.steps_since_meal < self.ATTACK_MAX_HUNGER):
                cave_candidates.append(c)
            else:
                farm.append(c)

        for c in eating:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave_candidates:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                # Farmers are too fragile for the Dragon's counterattacks.
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.RETURN_CAVE_THRESHOLD or c.hp <= 1:
                # Return before starvation sets in (or before dying).
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")