from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Build a warrior army from the farm economy and rotate warriors through the
    Cave. Farmers never leave the Village, so they eat on a relaxed schedule,
    which saves wheat for spawning warriors. Warriors keep a tight schedule
    because each cave trip costs them steps.
    """

    FARMER_EAT_THRESHOLD = 4    # farmers stay in the village and can eat less often
    WARRIOR_EAT_THRESHOLD = 2   # warriors eat as soon as they are back home
    CAVE_ENTRY_MAX = 1          # only fresh warriors (counter <= this) enter the cave
    CAVE_LEAVE_THRESHOLD = 3    # hard starvation limit for warriors in the cave
    RETREAT_HP = 1              # warriors at or below this HP go home
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _eat_threshold(self, c):
        return self.FARMER_EAT_THRESHOLD if c.role == "Farmer" else self.WARRIOR_EAT_THRESHOLD

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = max(0, environment.farm.wheat)

        hungry, free_farmers, fresh_warriors, others = [], [], [], []
        for c in components:
            if c.steps_since_meal >= self._eat_threshold(c):
                hungry.append(c)
            elif c.role == "Farmer":
                free_farmers.append(c)
            elif (c.role == "Warrior" and c.hp > self.RETREAT_HP
                  and c.steps_since_meal <= self.CAVE_ENTRY_MAX):
                fresh_warriors.append(c)
            else:
                others.append(c)

        # 1) Feed the hungry first. Starvation cannot be recovered from.
        for c in hungry:
            if budget > 0:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Reserve wheat only for villagers who will need a meal very soon
        #    (counter >= 3), then spend the rest on warriors via farmer pairs.
        #    Spawn-group members are not consumed, so pairs are reused.
        reserve = sum(1 for c in components if c.steps_since_meal >= 3)
        spawn_members = []
        while budget - reserve >= self.WARRIOR_COST and len(free_farmers) >= 2:
            spawn_members.append(free_farmers.pop())
            spawn_members.append(free_farmers.pop())
            budget -= self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Fresh warriors attack in the Cave.
        for c in fresh_warriors:
            environment.assign_group(c, "cave")

        # 4) Everyone else works the farm.
        for c in free_farmers:
            environment.assign_group(c, "farm")
        for c in others:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Farmers never fight; send them home.
            if c.role != "Warrior":
                environment.assign_group(c, "village")
                continue

            # Hard rules: leave before starvation or death.
            if c.hp <= self.RETREAT_HP or c.steps_since_meal >= self.CAVE_LEAVE_THRESHOLD:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")