

The last version broke everything because I made farmer spawning too aggressive (spawning farmers when we only had 3+ free). Let me go back to the proven 67% framework and make targeted improvements for seed=3:

1. **Always prioritize warrior spawning** - even with just 2 free farmers, if we have few warriors in cave
2. **Don't spawn farmers unless we truly have 4+ spare**
3. **When warriors in cave = 0, spawn immediately regardless of thresholds**
4. **Keep proven eat/cave thresholds (ssm >= 4)**

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_villagers = environment.warriors + environment.farmers
        total_villagers = len(all_villagers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        warriors_alive = len(environment.warriors)

        assignment = {}
        total_consumed = 0

        # Phase 1: Must-eat (ssm >= 4)
        for v in components:
            if v.steps_since_meal >= 4:
                assignment[id(v)] = "eat"
                total_consumed += 1

        free = [v for v in components if id(v) not in assignment]

        # Phase 2: Warriors - ssm <= 1 → cave, else eat now
        for w in free:
            if w.role == "Warrior":
                if w.steps_since_meal <= 1:
                    assignment[id(w)] = "cave"
                else:
                    assignment[id(w)] = "eat"
                    total_consumed += 1

        free_farmers = [v for v in free if id(v) not in assignment]

        # Count upcoming meals
        eating_now = set(id(v) for v in components if assignment.get(id(v)) == "eat")
        upcoming_meals = 0
        for v in all_villagers:
            if id(v) in eating_now:
                continue
            if v.steps_since_meal + 1 >= 4:
                upcoming_meals += 1

        # Phase 3: Spawn warriors aggressively
        # Priority: maintain at least 2 warriors in cave for attack coverage
        urgent = (warriors_in_cave == 0) or (warriors_alive == 0)
        need_more = urgent or (warriors_in_cave < 3)

        while len(free_farmers) >= 2 and need_more:
            cost = 12
            remaining_farmers = len(free_farmers) - 2
            farming_income = remaining_farmers * 5
            wheat_end = wheat - total_consumed - cost + farming_income
            if wheat >= cost and wheat_end >= upcoming_meals:
                assignment[id(free_farmers[0])] = "spawn warrior"
                assignment[id(free_farmers[1])] = "spawn warrior"
                total_consumed += cost
                free_farmers = free_farmers[2:]
                need_more = (warriors_in_cave < 3) or (urgent)
            else:
                break

        # Phase 4: Spawn a farmer for economy if we have many spare farmers
        # Only when we truly have surplus (3+ extra after reserving 1 for farming)
        if len(free_farmers) >= 3 and total_villagers < 10:
            cost = 10
            remaining_farmers = len(free_farmers) - 2
            farming_income = remaining_farmers * 5
            wheat_end = wheat - total_consumed - cost + farming_income
            if wheat >= cost and wheat_end >= upcoming_meals + 2:
                assignment[id(free_farmers[0])] = "spawn farmer"
                assignment[id(free_farmers[1])] = "spawn farmer"
                total_consumed += cost
                free_farmers = free_farmers[2:]

        # Phase 5: Remaining farmers farm
        for f in free_farmers:
            assignment[id(f)] = "farm"

        for v in components:
            environment.assign_group(v, assignment[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Leave at ssm >= 4: travel 1 step → village at ssm=5, eat safely
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1 and dragon_hp > 25 and step < 25:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```