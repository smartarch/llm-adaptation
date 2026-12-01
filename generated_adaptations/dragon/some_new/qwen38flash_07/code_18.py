from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        warriors = environment.warriors
        farmers = environment.farmers
        total_villagers = len(warriors) + len(farmers)
        total_w = len(warriors)
        cave_w = sum(1 for w in warriors if w.location == "Cave")

        # Categorize villagers
        must_eat = []
        warriors_cave = []   # sc 0-2: go to cave
        warriors_eat = []    # sc 3: eat to reset
        farmers_eat = []     # sc 3: eat to reset
        farmers_active = []  # sc 0-2: farm or spawn

        for c in components:
            sc = c.steps_since_meal
            if sc >= 4:
                must_eat.append(c)
            elif c.role == "Warrior":
                if sc == 3:
                    warriors_eat.append(c)
                else:
                    warriors_cave.append(c)
            else:
                if sc == 3:
                    farmers_eat.append(c)
                else:
                    farmers_active.append(c)

        # Mandatory eaters (sc >= 4)
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Warriors at sc=3 eat to reset (next step sc=0, go cave, arrive sc=1, 3 attacks)
        for c in warriors_eat:
            environment.assign_group(c, "eat")

        # Farmers at sc=3 eat
        for c in farmers_eat:
            environment.assign_group(c, "eat")

        # Warriors at sc 0-2 go to cave (stagger via different sc values)
        for c in warriors_cave:
            environment.assign_group(c, "cave")

        # Farmers: spawn warrior or farm
        spawn_pool = []
        farm_pool = list(farmers_active)

        # Aggressive spawning conditions
        need_more_warriors = (total_w < 4) or (cave_w < 2) or (total_villagers < 5)
        can_afford = wheat >= 12

        # Spawn while we need more warriors and have at least 2 farmers
        while len(farm_pool) >= 2 and can_afford and need_more_warriors:
            # If we'd be left with 0 farmers AND total_villagers >= 5, stop
            # (need someone to produce wheat)
            if total_villagers >= 5 and len(farm_pool) <= 2:
                break
            # Don't over-spawn
            projected_warriors = total_w + (len(spawn_pool) // 2)
            if projected_warriors >= 6:
                break
            spawn_pool.append(farm_pool.pop(0))
            spawn_pool.append(farm_pool.pop(0))
            wheat -= 12
            can_afford = wheat >= 12
            projected_warriors = total_w + (len(spawn_pool) // 2)
            projected_cave = cave_w
            need_more_warriors = (projected_warriors < 4) or (projected_cave < 2) or (total_villagers < 5)

        # Remaining farmers farm
        for c in farm_pool:
            environment.assign_group(c, "farm")

        # Spawn warriors
        for c in spawn_pool:
            environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")