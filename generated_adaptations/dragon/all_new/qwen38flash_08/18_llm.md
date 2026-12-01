

Looking at the failures, I found the critical bug: `environment.farm.wheat` doesn't update during assignments, so I must manually track wheat consumption. My spawn budget was using stale wheat values. I'll also simplify the reservation logic to be strictly correct (no farm income credit) and ensure every component gets assigned.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        # Track wheat manually since it doesn't update during assignments
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_villagers = environment.warriors + environment.farmers
        n_warriors = len(environment.warriors)
        n_total = len(all_villagers)

        # === STEP 1: EAT most-hungry villagers first ===
        eaten_ids = set()
        for c in sorted(components, key=lambda c: -c.steps_since_meal):
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, "eat")
                eaten_ids.add(id(c))
                wheat -= 1  # manually track

        remaining = [c for c in components if id(c) not in eaten_ids]
        if not remaining:
            return

        # === STEP 2: Compute how much wheat we must save for next-step meals ===
        meals_next = 0
        for v in all_villagers:
            if v.location == "Village" and id(v) not in eaten_ids:
                # Didn't eat this step; s_m will increase by 1 next step
                # Needs to eat soon if s_m + 1 >= 5  => s_m >= 4
                # Be safe: reserve if s_m >= 3
                if v.steps_since_meal >= 3:
                    meals_next += 1
            elif v.location == "Cave":
                # s_m >= 4 means will leave cave, arrive village at s_m=5, MUST eat next step
                if v.steps_since_meal >= 4:
                    meals_next += 1

        # === STEP 3: SPAWN warriors if wheat allows after meal reserves ===
        # Wheat here is already reduced by this step's meals
        # Must keep wheat - spawn_cost >= meals_next (conservative, no farm income credit)
        spawned_ids = set()

        # Build spawn pool: prefer farmers (warriors are more valuable elsewhere)
        pool = sorted(remaining, key=lambda c: (0 if c.role == "Farmer" else 1, c.steps_since_meal))

        while len(pool) - len(spawned_ids) >= 2 and n_warriors < 8:
            needed = 12 if True else 10
            if wheat - needed < meals_next:
                break
            cands = [c for c in pool if id(c) not in spawned_ids]
            if len(cands) < 2:
                break
            environment.assign_group(cands[0], "spawn warrior")
            environment.assign_group(cands[1], "spawn warrior")
            spawned_ids.add(id(cands[0]))
            spawned_ids.add(id(cands[1]))
            wheat -= 12
            n_warriors += 1

        # If < 5 villagers, try to spawn a farmer too
        if n_total < 5 and n_warriors > 0:
            cands = [c for c in pool if id(c) not in spawned_ids]
            if len(cands) >= 2 and wheat - 10 >= meals_next:
                environment.assign_group(cands[0], "spawn farmer")
                environment.assign_group(cands[1], "spawn farmer")
                spawned_ids.add(id(cands[0]))
                spawned_ids.add(id(cands[1]))

        remaining = [c for c in remaining if id(c) not in spawned_ids]
        if not remaining:
            return

        # === STEP 4: WARRIORS -> cave or farm ===
        for c in remaining:
            if c.role == "Warrior":
                if dragon_hp > 0 and c.steps_since_meal <= 2:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")

        # === STEP 5: FARMERS -> farm (or cave to finish dragon) ===
        for c in remaining:
            if c.role == "Farmer":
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