I’ll keep all Farmers in the Village, spawn a Farmer when the population is below five and there’s enough wheat, then use surplus wheat to build a Warrior force. Villagers due for meals are prioritized, and Cave Warriors rotate back early enough to eat before starving. The code assigns every component exactly once on each call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, environment.farm.wheat)
        total_villagers = len(environment.farmers) + len(environment.warriors)
        assigned = set()

        # Eat before the starvation threshold; prioritize the most overdue.
        due = sorted(
            (c for c in components if c.steps_since_meal >= 5),
            key=lambda c: c.steps_since_meal,
            reverse=True,
        )
        for c in due:
            if wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                wheat -= 1

        available = [c for c in components if id(c) not in assigned]

        # Establish a sustainable farming population. Farmers are never sent
        # to the Cave; use two Village Farmers to spawn a Farmer when needed.
        farmers_available = [c for c in available if c.role == "Farmer"]
        if (
            total_villagers < 5
            and len(farmers_available) >= 2
            and wheat >= 10 + total_villagers
        ):
            for c in farmers_available[:2]:
                environment.assign_group(c, "spawn farmer")
                assigned.add(id(c))
            wheat -= 10
        else:
            # Use surplus food to grow the attacking force. Preserve a meal
            # reserve for the current population, accounting for meals eaten.
            available = [c for c in components if id(c) not in assigned]
            reserve = total_villagers
            if len(available) >= 2 and wheat >= 12 + reserve:
                # Prefer using Village Warriors for spawning; otherwise use
                # Farmers, while keeping every Farmer in the Village.
                available.sort(key=lambda c: c.role != "Warrior")
                for c in available[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12

        # Explicitly assign every remaining villager.
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Return early so the Warrior can reach the Village and eat
            # before six consecutive steps without a meal.
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```