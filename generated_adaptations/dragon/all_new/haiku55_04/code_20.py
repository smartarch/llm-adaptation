from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed once a villager has gone this many steps without food
    EAT_THRESHOLD = 3
    # Village: villagers at or above this hunger are fed first
    URGENT_HUNGER = 4
    # Village: warriors with at most this hunger may start a Cave shift
    CAVE_ENTRY_MAX_HUNGER = 2
    # Cave: return to the Village at this hunger (leaves margin before starvation at 6)
    CAVE_HUNGER_LIMIT = 4
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _cave_returners_needing_meal(self, environment):
        # Cave villagers that will be back in the Village next step and need a meal
        count = 0
        for c in list(environment.warriors) + list(environment.farmers):
            if c.location == "Cave" and c.hp > 0:
                if c.steps_since_meal + 1 >= self.CAVE_HUNGER_LIMIT:
                    count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        budget = wheat

        assignments = {}

        # 1. Feed hungriest villagers first. Urgent ones (hunger >= 4) always come first.
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1

        rest = [c for c in components if id(c) not in assignments]

        # 2. Reserve wheat for meals due next step, in the Village and returning from the Cave
        reserve = sum(1 for c in rest if c.steps_since_meal + 1 >= self.EAT_THRESHOLD)
        reserve += self._cave_returners_needing_meal(environment)

        # 3. Spawn one warrior from surplus wheat. Prefer farmers as spawn sources.
        spawn_pair = []
        if dragon_alive and len(rest) >= 2 and budget - self.WARRIOR_COST >= reserve:
            pool = sorted(
                rest,
                key=lambda c: (0 if c.role == "Farmer" else 1, c.steps_since_meal),
            )
            spawn_pair = pool[:2]
            budget -= self.WARRIOR_COST

        for c in spawn_pair:
            assignments[id(c)] = ("spawn warrior", c)

        # 4. Warriors that are lightly fed start a Cave shift; everyone else farms
        for c in rest:
            if id(c) in assignments:
                continue
            if (c.role == "Warrior"
                    and dragon_alive
                    and c.hp > 0
                    and c.steps_since_meal <= self.CAVE_ENTRY_MAX_HUNGER):
                assignments[id(c)] = ("cave", c)
            else:
                assignments[id(c)] = ("farm", c)

        for group, c in assignments.values():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        for c in components:
            if c.hp <= 0 or not dragon_alive:
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.CAVE_HUNGER_LIMIT:
                # Return to eat before starvation reduces HP or stops damage
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")