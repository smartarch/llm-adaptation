

Looking at the failures, I need to fix:
1. **Wheat reservation**: Must reserve enough wheat for upcoming meals before spawning
2. **Not killing dragon**: Need more aggressive, consistent warrior attacks
3. **Warrior cave visits**: Only send warriors with ssm ≤ 1 so they get 2+ attacks before leaving
4. **All components must be assigned**: Ensure no component falls through

Let me redesign with a cleaner priority system: eat → warriors to cave → spawn (only with surplus wheat) → farm.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat

        # Get all villager info safely
        try:
            all_warriors = list(environment.warriors)
        except (TypeError, AttributeError):
            all_warriors = []
        try:
            all_farmers = list(environment.farmers)
        except (TypeError, AttributeError):
            all_farmers = []

        all_villagers = all_warriors + all_farmers
        total_villagers = len(all_villagers)

        # Estimate meals needed in next 2 steps for wheat reservation
        # Villagers in village with ssm>=4 will need to eat within 1-2 steps
        # Villagers in cave with ssm>=3 will travel back and need to eat in 1-2 steps
        meals_reserve = 0
        for v in all_villagers:
            if v.location == "Village" and v.steps_since_meal >= 4:
                meals_reserve += 1
            elif v.location == "Cave" and v.steps_since_meal >= 3:
                meals_reserve += 1

        # Categorize villagers in this village
        eat_now = []
        warriors_send_cave = []
        warriors_rest = []
        farmers_pool = []

        for c in components:
            if c.steps_since_meal >= 5:
                eat_now.append(c)
            elif c.steps_since_meal >= 3:
                eat_now.append(c)
            elif c.role == "Warrior":
                if c.steps_since_meal <= 1:
                    warriors_send_cave.append(c)
                else:
                    warriors_rest.append(c)
            else:
                farmers_pool.append(c)

        # 1) Assign eaters first (critical: starvation prevention)
        actual_meals = 0
        for c in eat_now:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
                actual_meals += 1
            else:
                # No wheat - farm to produce some
                environment.assign_group(c, "farm")

        # 2) Warriors that couldn't go to cave - assign to eat or farm
        for c in warriors_rest:
            if wheat > 0 and c.steps_since_meal >= 2:
                environment.assign_group(c, "eat")
                wheat -= 1
                actual_meals += 1
            else:
                environment.assign_group(c, "farm")

        # 3) Send warriors to cave (only if ssm <= 1 to guarantee 2+ attacks)
        for c in warriors_send_cave:
            environment.assign_group(c, "cave")

        # 4) Spawning with reserved wheat check
        # Available wheat after meals and estimated farming output
        num_farming = sum(1 for c in components if id(c) not in [id(x) for x in eat_now + warriors_rest + warriors_send_cave] and c not in eat_now and c not in warriors_rest and c not in warriors_send_cave)
        # More precise: count remaining farmers not yet assigned
        remaining_farmers = [c for c in farmers_pool]
        est_farming_output = sum(5 if c.role == "Farmer" else 2 for c in remaining_farmers)

        # Wheat after this step (conservative estimate)
        # wheat now reflects after meals. Spawning costs wheat. Farming adds wheat.
        # We need: wheat - spawn_cost + farming_output >= meals_reserve
        available_for_spawn = max(0, wheat + est_farming_output - meals_reserve)

        num_spawn_warriors = 0
        num_spawn_farmers = 0
        spawn_cost = 0

        warriors_count = len(all_warriors)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # Aggressive spawning for warriors (needed to kill dragon)
        if warriors_count < 3 and available_for_spawn >= 12 and len(remaining_farmers) >= 2:
            num_spawn_warriors = min(available_for_spawn // 12, len(remaining_farmers) // 2)
            spawn_cost = num_spawn_warriors * 12

        # Spawn farmers if have enough surplus and few villagers
        remaining_after_spawn_warriors = available_for_spawn - spawn_cost
        if len(all_villagers) < 5 and remaining_after_spawn_warriors >= 10 and len(remaining_farmers) >= 2 * (num_spawn_warriors + 1):
            num_spawn_farmers = 1
            spawn_cost += 10

        # Also: if no warriors at all, force spawn warriors
        if warriors_count == 0 and len(remaining_farmers) >= 2 and available_for_spawn >= 12:
            num_spawn_warriors = max(num_spawn_warriors, 1)
            num_spawn_farmers = 0
            spawn_cost = num_spawn_warriors * 12

        # Assign spawn groups
        spawn_assigned = set()
        idx = 0
        for _ in range(num_spawn_warriors):
            for _ in range(2):
                if idx < len(remaining_farmers):
                    environment.assign_group(remaining_farmers[idx], "spawn warrior")
                    spawn_assigned.add(id(remaining_farmers[idx]))
                    idx += 1

        for _ in range(num_spawn_farmers):
            for _ in range(2):
                if idx < len(remaining_farmers):
                    environment.assign_group(remaining_farmers[idx], "spawn farmer")
                    spawn_assigned.add(id(remaining_farmers[idx]))
                    idx += 1

        # 5) All remaining farmers go to farm
        for c in remaining_farmers:
            if id(c) not in spawn_assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Must leave to eat: at ssm=4 go village, arrive ssm=5, eat at ssm=5 (last safe step)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```