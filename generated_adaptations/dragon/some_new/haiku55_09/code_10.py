from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximize sustained damage on the Dragon while respecting the hard
    starvation limit. Wheat is spent on new warriors only after reserving
    enough for every villager's next meal, and every fresh, healthy warrior
    is sent to attack so the Dragon has little time to regenerate.
    """

    VILLAGE_EAT_THRESHOLD = 2   # village: eat once this many steps have passed without a meal
    CAVE_ENTRY_MAX = 1          # village: only fresh warriors (counter <= this) enter the cave
    CAVE_LEAVE_THRESHOLD = 3    # cave: leave for food at this counter (hard starvation limit)
    RETREAT_HP = 1              # warriors at or below this HP go home
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = max(0, environment.farm.wheat)

        hungry, free_farmers, ready_warriors, others = [], [], [], []
        for c in components:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD:
                hungry.append(c)
            elif c.role == "Farmer":
                free_farmers.append(c)
            elif (c.role == "Warrior" and c.hp > self.RETREAT_HP
                  and c.steps_since_meal <= self.CAVE_ENTRY_MAX):
                ready_warriors.append(c)
            else:
                others.append(c)

        # 1) Feed the hungry first. Starvation cannot be recovered from.
        for c in hungry:
            if budget > 0:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Reserve one wheat per villager for next step's meals, then spend
        #    the surplus on warriors. Spawn-group members are not consumed.
        reserve = len(components)
        spawn_members = []
        while budget - reserve >= self.WARRIOR_COST and len(free_farmers) >= 2:
            spawn_members.append(free_farmers.pop())
            spawn_members.append(free_farmers.pop())
            budget -= self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Every fresh, healthy warrior attacks. Cave staffing is read from
        #    environment.warriors so the Dragon keeps taking damage.
        for c in ready_warriors:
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