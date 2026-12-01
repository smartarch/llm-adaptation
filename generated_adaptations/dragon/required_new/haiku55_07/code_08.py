import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors strike the Dragon whenever they are healthy and fed.
    Spawning of new warriors uses any two free villagers (farmers first),
    since spawning only costs wheat and does not consume the villagers.
    Wheat is reserved for meals due next step, and each component is
    assigned exactly once.
    """

    EAT_AT = 2              # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 3      # cave warriors go home to eat at this hunger
    CAVE_MIN_HP = 2         # warriors at or below this HP go home
    WARRIOR_COST = 12
    FARMER_COST = 10
    FEW_FARMERS = 3         # build more farmers only while we have fewer than this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        n_farmers = len(environment.farmers)

        # Single source of truth: each component maps to exactly one group.
        groups = {}

        # 1) Mandatory meals, most hungry first, limited by available wheat.
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_AT]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        unfed = hungry[len(eating):]

        for c in eating:
            groups[id(c)] = (c, "eat")
        wheat_after_meals = wheat - len(eating)

        # Unfed hungry villagers cannot eat without wheat; keep them on the farm.
        for c in unfed:
            groups[id(c)] = (c, "farm")

        # Everyone else is free this step.
        free = [c for c in components if id(c) not in groups]

        # 2) Reserve wheat for meals due next step.
        reserve = sum(1 for c in free if c.steps_since_meal >= 1)
        spare = wheat_after_meals - reserve

        # 3) Spawning. Prefer warriors while the Dragon is alive; farmers first
        #    so that warriors keep attacking.
        spawn_ids = set()
        if dragon_alive and spare >= self.WARRIOR_COST and len(free) >= 2:
            pool = sorted(free, key=lambda c: 0 if c.role == "Farmer" else 1)
            pair = pool[:2]
            for c in pair:
                groups[id(c)] = (c, "spawn warrior")
                spawn_ids.add(id(c))
        elif n_farmers < self.FEW_FARMERS and spare >= self.FARMER_COST:
            free_farmers = [c for c in free if c.role == "Farmer"]
            if len(free_farmers) >= 2:
                for c in free_farmers[:2]:
                    groups[id(c)] = (c, "spawn farmer")
                    spawn_ids.add(id(c))

        # 4) Remaining free villagers: healthy, fed warriors attack; others farm.
        for c in free:
            if id(c) in groups:
                continue
            if (c.role == "Warrior" and dragon_alive
                    and c.hp > self.CAVE_MIN_HP
                    and c.steps_since_meal < self.EAT_AT):
                groups[id(c)] = (c, "cave")
            else:
                groups[id(c)] = (c, "farm")

        for c, group in groups.values():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        groups = {}
        for c in components:
            if c.role == "Farmer":
                groups[id(c)] = (c, "village")
            elif c.hp <= self.CAVE_MIN_HP or c.steps_since_meal >= self.CAVE_RETURN_AT:
                groups[id(c)] = (c, "village")
            else:
                groups[id(c)] = (c, "attack")

        for c, group in groups.values():
            environment.assign_group(c, group)