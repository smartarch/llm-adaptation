from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager must eat before reaching 6 steps without a meal.
    EAT_THRESHOLD = 3       # village: go eat when steps_since_meal >= this
    CAVE_ATTACK_LIMIT = 2   # cave: keep attacking while steps_since_meal <= this
    SPAWN_WARRIOR_COST = 12
    MIN_DRAGON_HP_FOR_SPAWN = 30

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assigned = set()

        # 1) Feed everyone who is getting close to starving.
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        for c in hungry:
            environment.assign_group(c, "eat")
            assigned.add(c)
        wheat -= len(hungry)  # each meal consumes 1 wheat

        rest = [c for c in components if c not in assigned]
        farmers_idle = [c for c in rest if c.role == "Farmer"]
        warriors_idle = [c for c in rest if c.role == "Warrior"]

        # 2) Spawn a new warrior if affordable and the fight is still going.
        if (wheat >= self.SPAWN_WARRIOR_COST
                and dragon_hp > self.MIN_DRAGON_HP_FOR_SPAWN
                and len(farmers_idle) >= 2):
            for c in farmers_idle[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(c)
            rest = [c for c in rest if c not in assigned]
            farmers_idle = [c for c in rest if c.role == "Farmer"]
            warriors_idle = [c for c in rest if c.role == "Warrior"]

        # 3) Send the remaining warriors to fight in the cave.
        for c in warriors_idle:
            environment.assign_group(c, "cave")
            assigned.add(c)

        # 4) Everyone else keeps farming to produce wheat.
        for c in farmers_idle:
            if c not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(c)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal <= self.CAVE_ATTACK_LIMIT:
                # Still fed enough: keep hitting the dragon.
                environment.assign_group(c, "attack")
            else:
                # Getting hungry: return to the village to eat.
                environment.assign_group(c, "village")