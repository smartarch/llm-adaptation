from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 3          # village: eat when steps_since_meal >= this
    CAVE_ATTACK_LIMIT = 2      # cave: attack while steps_since_meal <= this
    FARMER_COST = 10
    WARRIOR_COST = 12
    EARLY_FARMER_TARGET = 4    # build a wheat economy before warriors
    EARLY_STEP_LIMIT = 6       # economy phase ends after this step
    MAX_STEPS = 30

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
        for c in hungry:
            if wheat >= 1:
                assignment[c] = "eat"
                wheat -= 1

        rest = [c for c in components if c not in assignment]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2) Reserve wheat for meals due next step:
        #    village villagers that will be hungry, plus cave villagers returning.
        all_units = list(environment.warriors) + list(environment.farmers)
        reserve = sum(1 for c in rest if c.steps_since_meal >= 2)
        reserve += sum(1 for v in all_units
                       if v.location == "Cave" and v.steps_since_meal >= 2)

        total_farmers = len(environment.farmers)

        # 3) Spawning from idle farmers (spawners stay in the village).
        spawn_pool = list(farmers)
        while len(spawn_pool) >= 2 and environment.dragon.hp > 0:
            budget = wheat - reserve
            if budget >= self.WARRIOR_COST:
                cost, group = self.WARRIOR_COST, "spawn warrior"
            elif (step <= self.EARLY_STEP_LIMIT
                  and total_farmers < self.EARLY_FARMER_TARGET
                  and budget >= self.FARMER_COST):
                cost, group = self.FARMER_COST, "spawn farmer"
            else:
                break

            # Keep at least one farmer on the farm unless the wheat bank
            # is large enough to survive without it.
            if len(spawn_pool) - 2 < 1 and budget - cost < 10:
                break

            for c in spawn_pool[:2]:
                assignment[c] = group
            spawn_pool = spawn_pool[2:]
            wheat -= cost
            if group == "spawn farmer":
                total_farmers += 1

        farmers = [c for c in farmers if c not in assignment]

        # 4) Warriors fight in the cave.
        for c in warriors:
            assignment[c] = "cave"

        # 5) Remaining farmers: attack if the wheat bank covers the rest
        #    of the game (about one meal per villager every 3 steps),
        #    otherwise keep farming.
        total_units = len(all_units)
        remaining = max(0, self.MAX_STEPS - step)
        needed_wheat = total_units * remaining / 3.0
        bank_is_enough = (wheat - reserve) >= needed_wheat

        for c in farmers:
            assignment[c] = "cave" if bank_is_enough else "farm"

        # Every component is assigned exactly once.
        for c in components:
            environment.assign_group(c, assignment[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal <= self.CAVE_ATTACK_LIMIT:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")