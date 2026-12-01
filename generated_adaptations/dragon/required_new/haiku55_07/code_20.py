import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes damage on the Dragon. The Dragon regenerates only on steps with
    no attacker, so the Cave keeps a floor of attackers, and warriors leave
    the Cave in a staggered way so that the floor is maintained. Spare wheat
    is spent on new warriors. Each component is assigned exactly once.
    """

    EAT_AT = 2              # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 3      # cave warriors must go home to eat at this hunger
    CAVE_MIN_HP = 1         # warriors at or below this HP go home
    MIN_CAVE_ATTACKERS = 2  # keep at least this many attackers in the Cave
    MIN_FARMERS = 1         # always keep at least this many farmers farming
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        groups = {}

        # 1) Mandatory meals, most hungry first, limited by available wheat.
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_AT]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        unfed = hungry[len(eating):]

        for c in eating:
            groups[id(c)] = (c, "eat")
        for c in unfed:
            groups[id(c)] = (c, "farm")  # no wheat to eat; stays on the farm

        wheat_after_meals = wheat - len(eating)
        free = [c for c in components if id(c) not in groups]

        # 2) Reserve wheat only for villagers who will need food next step.
        reserve = sum(1 for c in free if c.steps_since_meal >= self.EAT_AT - 1)
        spare = wheat_after_meals - reserve

        # 3) Spawn warriors while the Dragon is alive and wheat allows.
        if dragon_alive and spare >= self.WARRIOR_COST and len(free) >= 2:
            free_farmers = [c for c in free if c.role == "Farmer"]
            spare_farmers = free_farmers[self.MIN_FARMERS:]
            if len(spare_farmers) >= 2:
                pair = spare_farmers[:2]
            else:
                pool = sorted(free, key=lambda c: 0 if c.role == "Farmer" else 1)
                pair = pool[:2]
            for c in pair:
                groups[id(c)] = (c, "spawn warrior")

        # 4) Cave attackers: keep a floor of attackers present in the Cave.
        cave_now = sum(1 for w in environment.warriors if w.location == "Cave")
        candidates = [
            c for c in free
            if id(c) not in groups
            and c.role == "Warrior"
            and c.hp > self.CAVE_MIN_HP
            and c.steps_since_meal < self.EAT_AT
        ]
        # Send the healthiest fed warriors first.
        candidates.sort(key=lambda c: (-c.hp, c.steps_since_meal))

        if dragon_alive:
            needed = max(0, self.MIN_CAVE_ATTACKERS - cave_now)
            # Fed warriors beyond the floor also go, so that damage is maximized.
            for c in candidates:
                groups[id(c)] = (c, "cave")

        # 5) Everyone else who is free stays on the farm.
        for c in free:
            if id(c) not in groups:
                groups[id(c)] = (c, "farm")

        for c, group in groups.values():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        groups = {}
        # Count attackers that would remain in the Cave if we send returners home.
        staying = []
        returning = []
        for c in components:
            if c.role == "Farmer":
                returning.append(c)
            elif c.hp <= self.CAVE_MIN_HP or c.steps_since_meal >= self.CAVE_RETURN_AT:
                returning.append(c)
            else:
                staying.append(c)

        # Keep the attacker floor: if too few would remain, hold back the
        # least hungry warrior from returning (only if it is not at risk).
        returning_warriors = [c for c in returning if c.role == "Warrior"
                              and c.hp > self.CAVE_MIN_HP
                              and c.steps_since_meal < self.CAVE_RETURN_AT]
        returning_warriors.sort(key=lambda c: c.steps_since_meal)
        while len(staying) < self.MIN_CAVE_ATTACKERS and returning_warriors:
            c = returning_warriors.pop(0)
            returning.remove(c)
            staying.append(c)

        for c in staying:
            groups[id(c)] = (c, "attack")
        for c in returning:
            groups[id(c)] = (c, "village")

        for c, group in groups.values():
            environment.assign_group(c, group)