

Looking at the optional test failures, I need to fix:
1. **Farmers should NOT go to cave early** - they should stay farming to build economy
2. **Warriors must attack at least 2 times before returning** - only send to cave with ssm ≤ 1, leave at ssm ≥ 4
3. **Spawn more aggressively** when there are few villagers/warriors and enough wheat

The optimal cycle for a warrior: arrive cave (ssm=1) → attack 3x (ssm 1→2→3→4) → go village (ssm=5) → eat (ssm=0). That's 3 attacks per 6-step cycle. With 3+ staggered warriors, we maintain ~2+ attacks/step = 6+ dmg/step.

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
        dragon_hp = environment.dragon.hp

        # Get counts safely
        try:
            all_warriors = list(environment.warriors)
        except TypeError:
            all_warriors = []
        try:
            all_farmers = list(environment.farmers)
        except TypeError:
            all_farmers = []

        total_villagers = len(all_warriors) + len(all_farmers)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")
        warriors_in_village = sum(1 for w in all_warriors if w.location == "Village")
        farmers_in_village = sum(1 for f in all_farmers if f.location == "Village")

        # Classify components in village
        must_eat = []
        eat_soon = []
        cave_ready_warriors = []
        farm_or_spawn_farmers = []

        for c in components:
            if c.steps_since_meal >= 5:
                must_eat.append(c)
            elif c.steps_since_meal >= 4:
                eat_soon.append(c)
            elif c.role == "Warrior":
                cave_ready_warriors.append(c)
            else:
                farm_or_spawn_farmers.append(c)

        # 1) Assign eaters (priority: must eat first)
        for c in must_eat:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                environment.assign_group(c, "farm")

        for c in eat_soon:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Spawning: aggressive warrior spawning
        spawn_consumed = set()
        num_spawn_warriors = 0
        num_spawn_farmers = 0

        # Need warriors for attacking
        need_more_warriors = (warriors_in_cave + warriors_in_village) < 3
        few_villagers = total_villagers < 5

        # Determine how many pairs we can spawn
        available_for_spawn = [c for c in farm_or_spawn_farmers if c.steps_since_meal < 4]
        max_pairs = len(available_for_spawn) // 2

        # Priority: spawn warriors if we need them
        if need_more_warriors or few_villagers:
            # Spawn warriors first
            while num_spawn_warriors * 2 < len(available_for_spawn) and wheat >= 12:
                num_spawn_warriors += 1
                wheat -= 12
            # Then spawn farmers if we still have pairs and excess wheat
            if few_villagers and len(available_for_spawn) - num_spawn_warriors * 2 >= 2 and wheat >= 10:
                # Keep 12 wheat per remaining villager as reserve
                remaining_needed = 12  # conservative
                if wheat >= remaining_needed + 10:
                    num_spawn_farmers = 1
                    wheat -= 10

        # Also spawn if there are NO warriors at all
        if len(all_warriors) == 0 and max_pairs >= 1 and wheat >= 12:
            num_spawn_warriors = max(num_spawn_warriors, 1)
            num_spawn_farmers = max(num_spawn_farmers, 0)

        # Assign spawn groups
        spawn_idx = 0
        for i in range(num_spawn_warriors):
            for j in range(2):
                if spawn_idx < len(available_for_spawn):
                    c = available_for_spawn[spawn_idx]
                    environment.assign_group(c, "spawn warrior")
                    spawn_consumed.add(id(c))
                    spawn_idx += 1

        for i in range(num_spawn_farmers):
            for j in range(2):
                if spawn_idx < len(available_for_spawn):
                    c = available_for_spawn[spawn_idx]
                    environment.assign_group(c, "spawn farmer")
                    spawn_consumed.add(id(c))
                    spawn_idx += 1

        # 3) Send warriors to cave (only if ssm <= 1 to ensure 2+ attacks per trip)
        for c in cave_ready_warriors:
            if c.steps_since_meal <= 1 and c.hp >= 2:
                environment.assign_group(c, "cave")
            elif c.steps_since_meal <= 2 and c.hp >= 3 and warriors_in_cave < 2:
                # Urgent: need attackers even if only 1 attack possible
                environment.assign_group(c, "cave")
            elif dragon_hp <= 15 and c.steps_since_meal <= 2:
                # Endgame desperation
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "eat")

        # 4) Assign remaining farmers: FARM ONLY (never send to cave unless desperate endgame)
        remaining_farmers = [c for c in farm_or_spawn_farmers if id(c) not in spawn_consumed]

        for c in remaining_farmers:
            # Only send farmer to cave in extreme endgame with no warriors
            if dragon_hp <= 5 and c.role == "Farmer" and c.hp >= 2 and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            elif c.steps_since_meal >= 4:
                if wheat > 0:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Leave cave to eat: ssm >= 4 means arrive village at ssm=5, eat at ssm=5 (safe, <6)
            # This ensures 2-3 attacks per cave visit
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            elif dragon_hp <= 3 and c.role == "Farmer":
                # Even farmers should attack in extreme endgame
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "attack")
```