from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed a villager once it has gone this many steps without food
    VILLAGE_EAT_THRESHOLD = 2
    # Village: villagers at or above this hunger are fed first, regardless of other needs
    URGENT_HUNGER = 3
    # Village: only warriors fed this recently go to the Cave
    CAVE_ENTRY_MAX_HUNGER = 1
    # Cave: return to the Village at this hunger level (leaves a step of margin before starvation)
    CAVE_HUNGER_LIMIT = 3
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        budget = wheat

        assignments = {}

        # 1. Feed villagers, hungriest first
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1
            elif c.steps_since_meal >= self.URGENT_HUNGER and budget < 1:
                # Cannot be fed; nothing else to do but keep them from wasting steps
                pass

        rest = [c for c in components if id(c) not in assignments]

        # Villagers who will reach the feeding threshold on the next step, if not fed now
        due_next_step = sum(
            1 for c in rest if c.steps_since_meal + 1 >= self.VILLAGE_EAT_THRESHOLD
        )

        # 2. Spawn a warrior only if wheat still covers the next step's meals
        spawn_pair = []
        if dragon_alive and budget - self.WARRIOR_COST >= due_next_step:
            free_farmers = [c for c in rest if c.role == "Farmer"]
            free_warriors = [c for c in rest if c.role == "Warrior"]
            pool = free_farmers + free_warriors
            if len(pool) >= 2:
                spawn_pair = pool[:2]
                budget -= self.WARRIOR_COST

        for c in spawn_pair:
            assignments[id(c)] = ("spawn warrior", c)

        # 3. Recently fed warriors attack; everyone else farms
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