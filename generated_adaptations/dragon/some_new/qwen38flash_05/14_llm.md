

Looking at the failures, the issues are:

1. **Wheat reservation during spawning**: I'm spending all wheat on warrior spawns without reserving enough for upcoming meals. Villagers with `steps_since_meal >= 3` will need to eat within 1-2 steps.
2. **Speed**: Currently 21 steps average. I can improve by spawning more aggressively (up to 3 warriors/step early), ensuring warriors don't waste time farming, and pushing all warriors to cave sooner.

The fix: before any spawn, count how many villagers across ALL locations will need meals in the next 2 steps, and reserve that much wheat.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _count_meals_due(self, environment):
        """Count villagers who will need to eat within the next 2 steps."""
        count = 0
        for v in environment.warriors:
            if v.steps_since_meal >= 3:
                count += 1
        for v in environment.farmers:
            if v.steps_since_meal >= 3:
                count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)

        assigned = set()
        remaining_wheat = wheat

        # Meals due soon (next 2 steps) across ALL villagers (both locations)
        meals_due = self._count_meals_due(environment)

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
                    meals_due = max(0, meals_due - 1)
                else:
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        # Priority 3: Farmers eat at s_m >= 4
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Farmer" and c.steps_since_meal >= 4:
                if remaining_wheat >= 1:
                    environment.assign_group(c, "eat")
                    assigned.add(id(c))
                    remaining_wheat -= 1
                    meals_due = max(0, meals_due - 1)
                else:
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        # Priority 4: Spawn warriors aggressively
        available = [c for c in components if id(c) not in assigned]
        target_warriors = 12
        if num_warriors < target_warriors and len(available) >= 2:
            # Reserve wheat for meals that are due soon
            max_spawns = min((remaining_wheat - meals_due) // 12, len(available) // 2)
            max_spawns = max(0, max_spawns)
            for i in range(max_spawns):
                c1 = available[i * 2]
                c2 = available[i * 2 + 1]
                if c1.steps_since_meal <= 4 and c2.steps_since_meal <= 4:
                    environment.assign_group(c1, "spawn warrior")
                    environment.assign_group(c2, "spawn warrior")
                    assigned.add(id(c1))
                    assigned.add(id(c2))
                    remaining_wheat -= 12

        # Priority 5: Spawn farmers if < 5 villagers (optional constraint)
        if total_villagers < 5:
            available = [c for c in components if id(c) not in assigned]
            farmers_avail = [c for c in available if c.role == "Farmer"]
            if len(farmers_avail) >= 2 and remaining_wheat - meals_due >= 10:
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
                if remaining_wheat - meals_due >= 1 and c.steps_since_meal >= 2:
                    environment.assign_group(c, "eat")
                    remaining_wheat -= 1
                    meals_due = max(0, meals_due - 1)
                elif c.hp >= 2 and c.steps_since_meal <= 2:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                assigned.add(id(c))

        # Priority 8: Remaining farmers farm
        available = [c for c in components if id(c) not in assigned]
        for c in available:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
                assigned.add(id(c))

        # Safety net: assign any remaining
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Farmers should never be in cave - send them back to village
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            # MUST leave at s_m >= 4: moving takes 1 step → arrive s_m=5 → eat next step
            elif c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP: retreat to avoid death
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Everyone else attacks
            else:
                environment.assign_group(c, "attack")
```