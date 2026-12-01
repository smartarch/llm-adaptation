from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rush with a strict eating cycle.

    Village:
      - villagers hungry for >= 3 steps eat (keeps starvation well below 6 steps)
      - two non-hungry farmers are used to spawn warriors when wheat allows
      - healthy, recently fed warriors go to the cave
      - everyone else farms

    Cave:
      - villagers hungry for >= 3 steps (or nearly dead) return to the village
      - everyone else attacks the dragon
    """

    HUNGER_THRESHOLD = 3      # return to village / eat when this hungry
    SPAWN_WHEAT_RESERVE = 0   # extra wheat kept beyond spawn cost
    WARRIOR_SPAWN_COST = 12
    MIN_HP_TO_CAVE = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat

        eat_list = []
        remaining = []
        for c in components:
            if c.steps_since_meal >= self.HUNGER_THRESHOLD:
                eat_list.append(c)
            else:
                remaining.append(c)

        # Wheat budget after paying for this step's meals
        budget = wheat - len(eat_list)

        # Spawn warriors: two non-hungry farmers per spawn when wheat suffices
        spawn_list = []
        if budget >= self.WARRIOR_SPAWN_COST + self.SPAWN_WHEAT_RESERVE:
            fed_farmers = [c for c in remaining
                           if c.role == "Farmer" and c.steps_since_meal <= 1]
            if len(fed_farmers) >= 2:
                spawn_list = fed_farmers[:2]

        spawn_ids = {id(c) for c in spawn_list}
        rest = [c for c in remaining if id(c) not in spawn_ids]

        cave_list = []
        farm_list = []
        for c in rest:
            if (c.role == "Warrior"
                    and c.hp >= self.MIN_HP_TO_CAVE
                    and c.steps_since_meal <= 1):
                cave_list.append(c)
            else:
                farm_list.append(c)

        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_list:
            environment.assign_group(c, "spawn warrior")
        for c in cave_list:
            environment.assign_group(c, "cave")
        for c in farm_list:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.HUNGER_THRESHOLD or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")