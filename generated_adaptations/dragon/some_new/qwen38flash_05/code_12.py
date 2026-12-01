import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)

        assigned = set()
        remaining_wheat = wheat

        # Priority 1: MUST eat (s_m >= 5) - will starve at s_m=6
        for c in components:
            if id(c) in assigned:
                continue
            if c.steps_since_meal >= 5:
                if remaining_wheat >= 1:
                    environment.assign_group(c, "eat")
                    assigned.add(id(c))
                    remaining_wheat -= 1
                else:
                    # No wheat available - can't eat, assign to farm
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        # Priority 2: Warriors eat at s_m >= 3 (ready to go to cave next step at s_m=0)
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.steps_since_meal >= 3:
                if remaining_wheat >= 1:
                    environment.assign_group(c, "eat")
                    assigned.add(id(c))
                    remaining_wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        # Priority 3: Farmers eat at s_m >= 4 (farm 3 steps, eat on 4th)
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Farmer" and c.steps_since_meal >= 4:
                if remaining_wheat >= 1:
                    environment.assign_group(c, "eat")
                    assigned.add(id(c))
                    remaining_wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        # Priority 4: Spawn warriors aggressively (need 2 villagers per spawn, 12 wheat each)
        available = [c for c in components if id(c) not in assigned]
        target_warriors = 10
        if num_warriors < target_warriors and len(available) >= 2 and remaining_wheat >= 12:
            max_spawns = min(remaining_wheat // 12, len(available) // 2)
            for i in range(max_spawns):
                c1 = available[i * 2]
                c2 = available[i * 2 + 1]
                if c1.steps_since_meal <= 3 and c2.steps_since_meal <= 3:
                    environment.assign_group(c1, "spawn warrior")
                    environment.assign_group(c2, "spawn warrior")
                    assigned.add(id(c1))
                    assigned.add(id(c2))
                    remaining_wheat -= 12

        # Priority 5: Spawn farmers if < 5 villagers and have spare farmers (optional constraint)
        if total_villagers < 5:
            available = [c for c in components if id(c) not in assigned]
            farmers_avail = [c for c in available if c.role == "Farmer" and c.steps_since_meal <= 3]
            if len(farmers_avail) >= 2 and remaining_wheat >= 10:
                environment.assign_group(farmers_avail[0], "spawn farmer")
                environment.assign_group(farmers_avail[1], "spawn farmer")
                assigned.add(id(farmers_avail[0]))
                assigned.add(id(farmers_avail[1]))
                remaining_wheat -= 10

        # Priority 6: Send healthy warriors to cave (s_m <= 2, hp >= 2)
        available = [c for c in components if id(c) not in assigned]
        warriors_to_cave = [c for c in available
                           if c.role == "Warrior" and c.hp >= 2 and c.steps_since_meal <= 2]
        warriors_to_cave.sort(key=lambda c: c.steps_since_meal)
        for c in warriors_to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        # Priority 7: Remaining warriors - eat if possible, else farm
        available = [c for c in components if id(c) not in assigned]
        for c in available:
            if c.role == "Warrior":
                if remaining_wheat >= 1 and c.steps_since_meal >= 2:
                    environment.assign_group(c, "eat")
                    remaining_wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                assigned.add(id(c))

        # Priority 8: Remaining farmers farm
        available = [c for c in components if id(c) not in assigned]
        for c in available:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
                assigned.add(id(c))

        # Priority 9: Absolute safety net - assign any remaining
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Farmers should never be in cave - send them back to village to farm
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            # MUST leave at s_m >= 4: moving takes 1 step → arrive s_m=5 → eat at s_m=5
            elif c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP: retreat to avoid death from dragon attacks
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise attack
            else:
                environment.assign_group(c, "attack")