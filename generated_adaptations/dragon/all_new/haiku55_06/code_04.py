from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 3        # village: eat when steps_since_meal >= this
    CAVE_ATTACK_LIMIT = 2    # cave: attack while steps_since_meal <= this
    SPAWN_WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assignment = {}

        # 1) Meals: most-starved first, limited by available wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = []
        for c in hungry:
            if wheat >= 1:
                assignment[c] = "eat"
                eaters.append(c)
                wheat -= 1
        # Hungry villagers we cannot feed fall through to the other groups below.

        rest = [c for c in components if c not in assignment]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2) Reserve wheat for meals due next step (not-yet-fed villagers
        #    in the village, plus villagers in the cave who will return hungry).
        next_needs = sum(1 for c in rest if c.steps_since_meal >= 2)
        next_needs += sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 2
        )

        # 3) Spawn a warrior if affordable, the dragon is alive, and there
        #    are two idle farmers to do it.
        if (environment.dragon.hp > 0
                and len(farmers) >= 2
                and wheat - self.SPAWN_WARRIOR_COST >= next_needs):
            for c in farmers[:2]:
                assignment[c] = "spawn warrior"
            wheat -= self.SPAWN_WARRIOR_COST
            farmers = farmers[2:]

        # 4) Idle warriors fight in the cave.
        for c in warriors:
            assignment[c] = "cave"

        # 5) Idle farmers keep producing wheat.
        for c in farmers:
            assignment[c] = "farm"

        # Every component is assigned exactly once.
        for c in components:
            environment.assign_group(c, assignment[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal <= self.CAVE_ATTACK_LIMIT:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")