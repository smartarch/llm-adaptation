

Looking at the failures:

1. **seed=3**: Dragon not killed - need more aggressive warrior spawning and better economy
2. **initial_wheat=15,seed=1**: Wheat reserve issue - not keeping enough wheat for upcoming meals after spawning
3. **no_initial_warriors**: Warriors arriving in cave with ssm=3 only get 1 attack. Need ssm≤1 in village before going to cave (arrive at ssm≤2, get ≥2 attacks)

Key fixes:
- Warriors in village with ssm≥2 should **eat** (not farm, not cave) - ensures 3 attacks per cave visit
- Proper wheat reserve calculation: `wheat - spawn_cost + farming_income >= upcoming_meals`
- Spawn farmers when we have 4+ spare farmers to boost wheat economy
- Aggressive while-loop warrior spawning as long as economics allow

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

        # Step 1: Must-eat (ssm >= 4: eat now, ssm resets to 0, safe)
        must_eat = [v for v in components if v.steps_since_meal >= 4]
        free = [v for v in components if v.steps_since_meal < 4]
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat -= len(must_eat)

        free_farmers = [v for v in free if v.role == "Farmer"]
        free_warriors = [v for v in free if v.role == "Warrior"]

        # Step 2: Warriors with ssm <= 1 → cave (arrive ssm<=2, get 2+ attacks)
        # Warriors with ssm >= 2 → eat now (waste a meal but get 3 attacks next cycle)
        warriors_to_cave = []
        warriors_to_eat = []
        for w in free_warriors:
            if w.steps_since_meal <= 1:
                warriors_to_cave.append(w)
            else:
                warriors_to_eat.append(w)

        for w in warriors_to_cave:
            environment.assign_group(w, "cave")
        for w in warriors_to_eat:
            environment.assign_group(w, "eat")
        wheat -= len(warriors_to_eat)

        # Step 3: Compute upcoming meals (who will need to eat next step)
        eaten_this_step = set(id(v) for v in must_eat) | set(id(v) for v in warriors_to_eat)
        upcoming_meals = 0
        for v in all_villagers:
            if id(v) in eaten_this_step:
                continue
            new_ssm = v.steps_since_meal + 1  # ssm increases by 1 if not eating
            if new_ssm >= 4:
                upcoming_meals += 1

        # Step 4: Aggressive warrior spawning while economics allow
        # Must ensure: wheat - spawn_cost + farming_income >= upcoming_meals
        while len(free_farmers) >= 2:
            spawn_cost = 12
            remaining_farmers_after = len(free_farmers) - 2
            farming_income = remaining_farmers_after * 5
            wheat_after = wheat - spawn_cost + farming_income
            if wheat >= spawn_cost and wheat_after >= upcoming_meals:
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                free_farmers = free_farmers[2:]
                wheat -= spawn_cost
            else:
                break

        # Step 5: Spawn farmer if we have plenty of extra farmers (boosts economy)
        if len(free_farmers) >= 4:
            spawn_cost = 10
            remaining_farmers_after = len(free_farmers) - 2
            farming_income = remaining_farmers_after * 5
            wheat_after = wheat - spawn_cost + farming_income
            if wheat >= spawn_cost and wheat_after >= upcoming_meals:
                environment.assign_group(free_farmers[0], "spawn farmer")
                environment.assign_group(free_farmers[1], "spawn farmer")
                free_farmers = free_farmers[2:]
                wheat -= spawn_cost

        # Step 6: All remaining farmers → farm (never send farmers to cave)
        for f in free_farmers:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Must leave cave at ssm >= 4 (travel 1 step → village at ssm=5, eat safely)
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1 and dragon_hp > 25 and step < 26:
                # Very low HP retreat to survive (unless near endgame)
                environment.assign_group(v, "village")
            else:
                # Attack prevents dragon's 5 HP/step regen
                environment.assign_group(v, "attack")
```