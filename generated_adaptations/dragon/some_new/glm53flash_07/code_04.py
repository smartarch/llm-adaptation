from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Reserve wheat for meals that will be due soon (all villagers everywhere)
        all_villagers = environment.warriors + environment.farmers
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)

        num_warriors = len(environment.warriors)
        cave_villagers = [v for v in all_villagers if v.location == "Cave"]
        attackers_needed = max(0, dragon_hp // 3 + 2 - len(cave_villagers))

        assigned = set()
        eating = []
        going_cave = []
        farming = []

        for c in components:
            if c.steps_since_meal >= 4 and wheat - len(eating) >= 1:
                eating.append(c)
            elif c.role == "Warrior" and c.hp >= 3 and attackers_needed > len(going_cave):
                going_cave.append(c)
            else:
                farming.append(c)

        # Meals
        for c in eating:
            environment.assign_group(c, "eat")
            wheat -= 1
            assigned.add(id(c))

        # Spawning: prefer warriors; only spawn what we can afford after reserves
        spawn_pairs = []
        pool = [c for c in farming if c not in eating]
        want_warriors = num_warriors < 4 or dragon_hp > len(cave_villagers) * 3
        if want_warriors:
            while len(pool) >= 2 and wheat - reserve >= 12:
                spawn_pairs.append(("spawn warrior", pool.pop(0), pool.pop(0)))
                wheat -= 12
        if len(environment.farmers) < 2 and len(pool) >= 2 and wheat - reserve >= 10:
            spawn_pairs.append(("spawn farmer", pool.pop(0), pool.pop(0)))
            wheat -= 10

        for group, a, b in spawn_pairs:
            environment.assign_group(a, group)
            environment.assign_group(b, group)
            assigned.add(id(a))
            assigned.add(id(b))

        # Everyone else: healthy warriors to the cave, rest farm
        for c in components:
            if id(c) in assigned:
                continue
            if c in farming and c.role == "Warrior" and c.hp >= 3 and attackers_needed > len(going_cave):
                environment.assign_group(c, "cave")
                going_cave.append(c)
            elif c in farming and c.hp >= 3 and attackers_needed > len(going_cave) and dragon_hp > 0 and len(environment.warriors) == 0:
                # If no warriors exist at all, farmers must go attack
                environment.assign_group(c, "cave")
                going_cave.append(c)
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")