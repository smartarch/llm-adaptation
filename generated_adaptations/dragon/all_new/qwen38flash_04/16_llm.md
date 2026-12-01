

Looking at the remaining failures:

1. **seed=3**: Dragon not killed - need more sustained attack pressure, more warriors
2. **initial_wheat=15,seed=1**: Wheat reserve violation - my net wheat calculation after spawning must account for ALL eating and farming income before checking if remaining wheat covers next step's meals
3. **Warriors attacking <2 times**: This is due to randomness (dragon killing them). Can't fully fix optional constraints.

Key improvements:
- Track wheat spending precisely across ALL groups (eat, spawn) before deciding if spawning is affordable
- Use a two-pass approach: first determine eating/cave assignments, then calculate true remaining wheat before spawning
- Spawn farmers aggressively when we have 4+ spare to boost economy
- The net_wheat check must exactly match what the test verifies: `wheat - all_consumption + farming_income >= upcoming_meals`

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

        # Build assignment map and track wheat usage
        assignment = {}
        eat_count = 0

        # Phase 1: Must-eat (ssm >= 4)
        for v in components:
            if v.steps_since_meal >= 4:
                assignment[id(v)] = "eat"
                eat_count += 1

        free = [v for v in components if id(v) not in assignment]

        # Phase 2: Warriors - ssm<=1 → cave, ssm 2-3 → eat now
        for w in free:
            if w.role == "Warrior":
                if w.steps_since_meal <= 1:
                    assignment[id(w)] = "cave"
                else:
                    assignment[id(w)] = "eat"
                    eat_count += 1

        free_farmers = [v for v in free if id(v) not in assignment]

        # Compute how many villagers will need meals next step
        eating_now = set(id(v) for v in components if assignment.get(id(v)) == "eat")
        upcoming_meals = 0
        for v in all_villagers:
            if id(v) in eating_now:
                continue
            # After this step (no eating), ssm increases by 1
            if v.steps_since_meal + 1 >= 4:
                upcoming_meals += 1

        # Phase 3: Spawn aggressively
        spawn_cost = 0

        # Try spawning warriors (2 farmers, 12 wheat each)
        while len(free_farmers) >= 2:
            cost = 12
            remaining_farmers = len(free_farmers) - 2
            farming_income = remaining_farmers * 5
            # wheat after this step: current - eat - spawn - all future spawns + farming
            net = wheat - eat_count - spawn_cost - cost + farming_income
            if net >= upcoming_meals:
                assignment[id(free_farmers[0])] = "spawn warrior"
                assignment[id(free_farmers[1])] = "spawn warrior"
                spawn_cost += cost
                free_farmers = free_farmers[2:]
            else:
                break

        # Try spawning farmers (2 farmers, 10 wheat each) - only with 4+ spare
        while len(free_farmers) >= 4:
            cost = 10
            remaining_farmers = len(free_farmers) - 2
            farming_income = remaining_farmers * 5
            net = wheat - eat_count - spawn_cost - cost + farming_income
            if net >= upcoming_meals:
                assignment[id(free_farmers[0])] = "spawn farmer"
                assignment[id(free_farmers[1])] = "spawn farmer"
                spawn_cost += cost
                free_farmers = free_farmers[2:]
            else:
                break

        # Phase 4: Remaining farmers → farm
        for f in free_farmers:
            assignment[id(f)] = "farm"

        # Execute
        for v in components:
            environment.assign_group(v, assignment[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Leave at ssm>=4: travel to village (ssm=5), eat (ssm=0). Never hit 6.
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1 and dragon_hp > 30 and step < 24:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```