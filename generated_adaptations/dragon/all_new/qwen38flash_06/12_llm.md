

Looking at the failures, I need to:
1. Fix starvation - properly reserve wheat for upcoming meals and send warriors home at sm=4 in cave
2. Kill dragon faster - ensure continuous attacks (dragon regen only triggers when NO ONE attacks)
3. Keep wheat reserve for imminent meals

Key insights:
- Warrior safe rotation: Eat(0)→Cave(1)→Atk(2)→Atk(3)→Atk(4)→Village(5, eat at sm=5)
- Must send to village at sm=4 in cave, must eat at sm=4-5 in village
- Reserve wheat for all villagers who will need to eat in next 2 steps
- Dragon regen only happens when nobody attacks - need at least 1 attack/step

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)

        # Calculate upcoming meal needs over next few steps
        # Villagers with sm >= 3 will need to eat within 2 steps
        upcoming_meals = 0
        for w in all_warriors:
            if w.steps_since_meal >= 3:
                upcoming_meals += 1
        for f in all_farmers:
            if f.steps_since_meal >= 3:
                upcoming_meals += 1
        # Warriors currently in cave will need to eat when they return
        cave_warriors = [c for c in all_warriors if c.location == "Cave"]
        cave_farmers = [c for c in all_farmers if c.location == "Cave"]
        for w in cave_warriors + cave_farmers:
            if w.steps_since_meal >= 3:
                upcoming_meals += 1

        # Reserve wheat for upcoming meals
        reserve = upcoming_meals + 2  # +1 safety
        available_wheat = wheat - reserve

        assignments = {}

        # P1: MUST EAT (sm >= 5) - these villagers will starve otherwise
        must_eat = [c for c in components if c.steps_since_meal >= 5]
        for c in must_eat:
            if available_wheat >= 1:
                assignments[c] = "eat"
                available_wheat -= 1
            else:
                assignments[c] = "eat"  # Must eat even if it goes to 0

        # P2: SHOULD EAT (sm >= 4) - to avoid starving next step
        should_eat = [c for c in components if c not in assignments and c.steps_since_meal >= 4]
        for c in should_eat:
            if available_wheat >= 1:
                assignments[c] = "eat"
                available_wheat -= 1

        # P3: Spawn warrior if few warriors and wheat allows
        remaining = [c for c in components if c not in assignments]
        if total_warriors < 5 and dragon_hp > 0 and available_wheat >= 12:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 4]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn warrior"
                assignments[spawn_pool[1]] = "spawn warrior"
                available_wheat -= 12
                remaining = [c for c in remaining if c not in assignments]

        # P4: Spawn farmer if very few farmers (need production)
        remaining = [c for c in components if c not in assignments]
        if total_farmers < 2 and available_wheat >= 10 and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 4]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn farmer"
                assignments[spawn_pool[1]] = "spawn farmer"
                available_wheat -= 10
                remaining = [c for c in remaining if c not in assignments]

        # P5: Send warriors to cave - only if we can guarantee enough farm production
        # to feed them when they return (they'll be gone ~4 steps)
        # Keep at least enough farmers producing to cover future meals
        remaining = [c for c in components if c not in assignments]
        num_farmers_in_village = len([c for c in components if c not in assignments and c.role == "Farmer"])
        
        # Estimate wheat production if we send warriors:
        # Farmers staying = num_farmers_in_village, producing 5 each
        # Warriors sent = will come back in ~4 steps and need 1 meal
        warriors_to_send = sorted(
            [c for c in remaining if c.role == "Warrior" and c.steps_since_meal <= 1 and c.hp >= 4],
            key=lambda x: x.steps_since_meal
        )
        
        for w in warriors_to_send:
            # Can we afford this warrior's future meal?
            # After sending, farm produces 5*num_farmers_staying per step
            # Warrior needs 1 meal when back. Just check we have enough farmers
            # and some wheat buffer
            num_farmers_after = num_farmers_in_village  # farmers don't go to cave
            if num_farmers_after >= 1 and available_wheat >= 0:
                assignments[w] = "cave"
                num_farmers_in_village -= 0  # farmers stay
            else:
                assignments[w] = "farm"

        # P6: Rest farms
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            # Dragon dead - go home
            if dragon_hp <= 0:
                environment.assign_group(c, "village")
                continue

            # MUST leave to eat: sm=4 in cave → travel(5, arrive village sm=5) → eat(5→0)
            # sm=5 in cave → travel(6, arrive village sm=6) → STARVE. So leave at sm>=4.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Very low HP - retreat
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # Attack
            environment.assign_group(c, "attack")
```