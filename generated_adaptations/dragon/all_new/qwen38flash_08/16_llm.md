

The issue is that my reservation doesn't properly account for villagers in the Cave who will return to the Village and need to eat very soon. I need to compute the reserve more carefully, accounting for villagers who will cycle back from the Cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_villagers = environment.warriors + environment.farmers

        # Sort by hunger priority (most urgent first)
        remaining = sorted(components, key=lambda c: -c.steps_since_meal)
        assigned = set()

        # === PRIORITY 1: EAT (s_m >= 3 for safety) ===
        meals_this_step = 0
        for c in remaining:
            if c.steps_since_meal >= 3 and wheat >= meals_this_step + 1:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                meals_this_step += 1

        remaining = [c for c in remaining if id(c) not in assigned]
        if not remaining:
            return

        # === PRIORITY 2: SPAWN with proper reservation ===
        # Compute meals needed next step:
        # - Village villagers not eating this step with s_m >= 2 (need to eat within 2 steps)
        # - Cave villagers with s_m >= 3 (will arrive village at s_m=4+, need to eat next step)
        # We must ensure wheat - meals_this_step - spawn_cost + farm_income >= meals_next_step
        
        # Estimate meals needed next step for ALL villagers
        meals_next_step = 0
        for v in all_villagers:
            if v.location == "Village":
                # If this villager is in our components and ate this step, skip
                if id(v) in assigned:
                    continue
                if v.steps_since_meal >= 2:
                    meals_next_step += 1
            else:
                # In cave: if s_m >= 3, will return and need to eat soon
                if v.steps_since_meal >= 3:
                    meals_next_step += 1

        # Estimate farm income from remaining villagers (conservative: only count farmers)
        # Warriors will mostly go to cave, farmers will farm
        farm_income_est = sum(5 for c in remaining if c.role == "Farmer" 
                              and c.steps_since_meal < 3) + \
                          sum(2 for c in remaining if c.role == "Warrior" 
                              and c.steps_since_meal > 2)

        n_warriors = len(environment.warriors)
        n_total = len(all_villagers)

        # Available for spawning: wheat - meals_this_step + farm_income - meals_next_step
        spawn_budget = wheat - meals_this_step + farm_income_est - meals_next_step

        spawned = set()
        w_rem = [c for c in remaining if c.role == "Warrior"]
        f_rem = [c for c in remaining if c.role == "Farmer"]

        # Spawn warriors aggressively when budget allows
        if spawn_budget >= 12 and len(remaining) >= 2 and n_warriors < 8:
            pool = f_rem + w_rem
            for c in pool[:2]:
                environment.assign_group(c, "spawn warrior")
                spawned.add(id(c))
                spawn_budget -= 12

            # If population < 5, also try farmer spawn
            if n_total < 5 and spawn_budget >= 10:
                pool2 = [c for c in remaining if id(c) not in spawned]
                if len(pool2) >= 2:
                    for c in pool2[:2]:
                        environment.assign_group(c, "spawn farmer")
                        spawned.add(id(c))
                        spawn_budget -= 10

        elif n_total < 5 and spawn_budget >= 10 and len(remaining) >= 2:
            pool2 = [c for c in remaining]
            for c in pool2[:2]:
                environment.assign_group(c, "spawn farmer")
                spawned.add(id(c))
                spawn_budget -= 10

        remaining = [c for c in remaining if id(c) not in spawned]
        if not remaining:
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # === PRIORITY 3: SEND WARRIORS TO CAVE ===
        for c in warriors_rem:
            if dragon_hp > 0 and c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # === PRIORITY 4: FARMERS FARM ===
        for c in farmers_rem:
            if dragon_hp > 0 and dragon_hp <= 3 and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```

**Key fix**: I now compute the `spawn_budget` by accounting for:
1. Wheat spent on meals this step
2. Estimated farm income from villagers who will farm this step  
3. Meals needed next step for ALL villagers (including those in the Cave who will return with high `steps_since_meal`)

This prevents spending all wheat on spawns when villagers in the Cave are about to cycle back and need food.