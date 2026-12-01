from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rotation with strict starvation safety.

    Village: feed villagers at 2 steps without food (most urgent first, only
    while wheat lasts), spawn warriors only when wheat covers the cost plus
    upcoming meals, send fed warriors to the Cave, and farm otherwise.

    Cave: attack, but retreat at 2 steps without food so the walk home and the
    meal always finish before the 6-step starvation limit. No villager is kept
    in the Cave past its safe window, even if that lets the Dragon regenerate.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 2     # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1    # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FINISH_DRAGON_HP = 15      # farmers join the attack only when the Dragon is this low
    FARMER_MIN_HP_FOR_CAVE = 3
    SPAWN_MARGIN = 1           # extra wheat kept beyond the meals due soon

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decision = [None] * n
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # 1) Feed the most urgent villagers first, only while wheat lasts.
        eat_candidates = [i for i in range(n)
                          if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        eat_candidates.sort(key=lambda i: components[i].steps_since_meal, reverse=True)
        for i in eat_candidates:
            if wheat >= 1:
                decision[i] = "eat"
                wheat -= 1

        # 2) Spawn a warrior only if wheat covers the cost plus upcoming meals.
        soon_needing_food = sum(1 for i in range(n)
                                if components[i].steps_since_meal >= 1)
        reserve = soon_needing_food + self.SPAWN_MARGIN
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        if len(free_farmers) >= 2 and wheat - self.WARRIOR_SPAWN_WHEAT >= reserve:
            for i in free_farmers[:2]:
                decision[i] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Fed warriors go to the Cave.
        for i in range(n):
            if (decision[i] is None
                    and components[i].role == "Warrior"
                    and components[i].steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 4) Healthy, fed farmers join the final attack.
        for i in range(n):
            c = components[i]
            if (decision[i] is None
                    and c.role == "Farmer"
                    and dragon_hp <= self.FINISH_DRAGON_HP
                    and c.hp >= self.FARMER_MIN_HP_FOR_CAVE
                    and c.steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 5) Everyone else works the farm.
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Retreat before the starvation window closes. This takes priority
            # over dealing damage or stopping Dragon regeneration.
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                environment.assign_group(c, "village")
            # Fragile farmers retreat so the Dragon's area attack cannot kill them.
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")