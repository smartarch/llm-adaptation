from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while farmers keep the wheat economy running.
    Villagers are fed before they can starve, warriors retreat when badly hurt,
    and spare wheat is used to spawn extra warriors while the Dragon is still healthy.
    """

    EAT_THRESHOLD_VILLAGE = 2      # eat in village when this many steps without a meal
    CAVE_RETURN_THRESHOLD = 4      # leave cave to eat when this many steps without a meal
    RETREAT_HP = 2                 # warriors at or below this HP retreat to village
    SPAWN_WHEAT_THRESHOLD = 14     # wheat needed before spawning (12 + small reserve)
    SPAWN_DRAGON_HP_MIN = 20       # only reinforce while the dragon is still alive enough

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Villagers that need to eat right now go to "eat" (they do not farm this step).
        hungry = []
        fed_farmers = []
        fed_warriors = []
        others = []

        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE:
                hungry.append(c)
            elif c.role == "Warrior":
                fed_warriors.append(c)
            else:
                if c.role == "Farmer":
                    fed_farmers.append(c)
                else:
                    others.append(c)

        # Eat: consumes 1 wheat each. Make sure we can afford it.
        eat_budget = max(0, wheat)
        for c in hungry:
            if eat_budget > 0:
                environment.assign_group(c, "eat")
                eat_budget -= 1
            else:
                # Cannot afford food; keep it on the farm to earn wheat.
                environment.assign_group(c, "farm")

        # Warriors that are healthy and fed go to the Cave to fight.
        # Warriors with low HP stay in the village to recover from the threat.
        for c in fed_warriors:
            if c.hp > self.RETREAT_HP and c.steps_since_meal <= 1 and dragon_hp > 0:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Decide whether to spawn a new warrior using two fed farmers.
        spawn_pair = []
        if (wheat >= self.SPAWN_WHEAT_THRESHOLD
                and dragon_hp >= self.SPAWN_DRAGON_HP_MIN
                and len(fed_farmers) >= 2):
            spawn_pair = fed_farmers[:2]
        spawn_ids = {id(c) for c in spawn_pair}

        for c in spawn_pair:
            environment.assign_group(c, "spawn warrior")

        # Remaining farmers and any other villagers work on the farm.
        for c in fed_farmers:
            if id(c) not in spawn_ids:
                environment.assign_group(c, "farm")

        for c in others:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Starvation is imminent: return to village to eat.
            if c.steps_since_meal >= self.CAVE_RETURN_THRESHOLD:
                environment.assign_group(c, "village")
                continue

            # Badly hurt warriors retreat to survive.
            if c.role == "Warrior" and c.hp <= self.RETREAT_HP:
                environment.assign_group(c, "village")
                continue

            # Only warriors deal meaningful damage; farmers in the cave go home
            # to keep the wheat economy running.
            if c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")