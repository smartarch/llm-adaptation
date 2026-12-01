

The only **required** failure is seed=3 where the dragon isn't killed. The problem is insufficient sustained attack pressure due to warrior deaths and slow replacement. Key improvements:

1. **Spawn warriors even more aggressively** - only need 2 farmers + 12 wheat, minimal reserve
2. **Keep only 1 farmer minimum** - send ALL excess farmers to spawn warriors, not farm
3. **Spawn farmers early** when we have 4+ spare to build wheat economy for faster warrior production
4. **Warriors with ssm=0 go to cave** (best: 3 attacks), ssm=1 also go (2 attacks)
5. **Relax upcoming_meals check** slightly to allow more spawning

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

        # Track assignments and wheat spending
        assignment = {}
        total_consumed = 0  # wheat consumed by eating + spawning

        # Phase 1: Must-eat (ssm >= 4) - critical, cannot skip
        for v in components:
            if v.steps_since_meal >= 4:
                assignment[id(v)] = "eat"
                total_consumed += 1

        free = [v for v in components if id(v) not in assignment]

        # Phase 2: Warriors - send to cave if ssm <= 1, else eat now
        for w in free:
            if w.role == "Warrior":
                if w.steps_since_meal <= 1:
                    assignment[id(w)] = "cave"
                else:
                    assignment[id(w)] = "eat"
                    total_consumed += 1

        free_farmers = [v for v in free if id(v) not in assignment]

        # Count upcoming meals for next step
        eating_now = set(id(v) for v in components if assignment.get(id(v)) == "eat")
        upcoming_meals = 0
        for v in all_villagers:
            if id(v) in eating_now:
                continue
            if v.steps_since_meal + 1 >= 4:
                upcoming_meals += 1

        # Phase 3: Spawn warriors aggressively
        # We need minimum 1 farmer farming for wheat income
        min_farmers = 1
        while len(free_farmers) > min_farmers + 1:
            cost = 12
            remaining_farmers_after = len(free_farmers) - 2
            farming_income = remaining_farmers_after * 5
            wheat_end_step = wheat - total_consumed - cost + farming_income
            if wheat_end_step >= upcoming_meals and wheat >= cost:
                assignment[id(free_farmers[0])] = "spawn warrior"
                assignment[id(free_farmers[1])] = "spawn warrior"
                total_consumed += cost
                free_farmers = free_farmers[2:]
            else:
                break

        # Phase 4: Spawn a farmer if we have 3+ extra (boosts economy for more warriors later)
        while len(free_farmers) > min_farmers + 2:
            cost = 10
            remaining_farmers_after = len(free_farmers) - 2
            farming_income = remaining_farmers_after * 5
            wheat_end_step = wheat - total_consumed - cost + farming_income
            if wheat_end_step >= upcoming_meals and wheat >= cost:
                assignment[id(free_farmers[0])] = "spawn farmer"
                assignment[id(free_farmers[1])] = "spawn farmer"
                total_consumed += cost
                free_farmers = free_farmers[2:]
            else:
                break

        # Phase 5: Remaining farmers farm
        for f in free_farmers:
            assignment[id(f)] = "farm"

        # Execute all assignments
        for v in components:
            environment.assign_group(v, assignment[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Leave at ssm >= 4: travel 1 step, arrive village ssm=5, eat safely
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1 and dragon_hp > 25 and step < 25:
                # Low HP warrior retreats unless endgame
                environment.assign_group(v, "village")
            else:
                # Attack to prevent dragon regen of 5 HP/step
                environment.assign_group(v, "attack")
```