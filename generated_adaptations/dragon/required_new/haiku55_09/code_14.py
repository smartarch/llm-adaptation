from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Alternating Warrior strike with budgeted feeding.

    Warriors are split into two halves (A and B). Each step, one half is sent
    to the Cave while the other stays in the Village, so the Dragon always has
    an attacker and does not regenerate. Villagers are fed in the Village in
    order of hunger, limited by wheat. Farmers farm, spawn Warriors, and join
    the attack late when the Dragon is weak and wheat allows.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2          # feed in the Village at this many steps without a meal
    RETURN_THRESHOLD = 3        # leave the Cave at this hunger level
    MIN_HP_TO_FIGHT = 2         # below this, a villager retreats
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 26
    FARMER_JOIN_DRAGON_HP = 55
    FARMER_JOIN_MARGIN = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.half = {}          # id(villager) -> 0 or 1
        self._next_half = 0

    def _half_of(self, c):
        if id(c) not in self.half:
            self.half[id(c)] = self._next_half
            self._next_half ^= 1
        return self.half[id(c)]

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        assigned = {}

        # 1) Feeding: hungriest first, limited by wheat.
        by_hunger = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in by_hunger:
            if c.steps_since_meal >= self.FEED_THRESHOLD and budget >= 1:
                assigned[id(c)] = "eat"
                budget -= 1

        not_fed = [c for c in components if id(c) not in assigned]

        # 2) Reserve: meals due next step among those not fed this step.
        due_next_step = sum(
            1 for c in not_fed if c.steps_since_meal + 1 >= self.FEED_THRESHOLD
        )

        # 3) Spawn a Warrior from two fed Farmers if the reserve still holds.
        spawners = [c for c in not_fed
                    if c.role == "Farmer" and c.steps_since_meal < self.FEED_THRESHOLD]
        if (step < self.SPAWN_CUTOFF_STEP
                and len(spawners) >= 2
                and budget - self.WARRIOR_COST >= due_next_step):
            for c in spawners[:2]:
                assigned[id(c)] = "spawn warrior"
            budget -= self.WARRIOR_COST

        # 4) Send one Warrior half to the Cave; the other half stays home.
        active_half = step % 2
        dragon_hp = environment.dragon.hp
        farmers_can_join = (dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                            and budget >= due_next_step + self.FARMER_JOIN_MARGIN)
        for c in components:
            if id(c) in assigned:
                continue
            fed_soon = c.steps_since_meal < self.FEED_THRESHOLD
            if (c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT
                    and fed_soon and self._half_of(c) == active_half):
                assigned[id(c)] = "cave"
            elif (c.role == "Farmer" and farmers_can_join
                  and c.hp > self.MIN_HP_TO_FIGHT and fed_soon):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp <= 1:
                environment.assign_group(c, "village")
            elif c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT:
                environment.assign_group(c, "attack")
            elif (c.role == "Farmer" and dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                  and c.hp >= self.MIN_HP_TO_FIGHT):
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")