

Looking at all the failures, I need to fix several critical bugs:

1. **`break` statement** causes some components to never be assigned
2. **No wheat checks** before assigning to "eat" or "spawn"
3. **No wheat reservation** for upcoming meals (spending all wheat on spawning)
4. **Wheat budgeting** must account for production + consumption per step

**New strategy:**
- Carefully budget wheat: reserve for upcoming meals before spawning
- Send warriors to cave ASAP (they're poor farmers anyway)
- Farmers farm exclusively to produce wheat for spawning/feeding
- Spawn warriors aggressively but only with surplus wheat
- In cave: attack until `steps_since_meal >= 4`, then return
- Endgame: dump everyone at dragon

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

        # --- Phase 1: Handle MUST-EAT villagers (steps_since_meal >= 4) ---
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        # Count meals we can afford
        meals_affordable = min(len(must_eat), max(0, wheat))
        # Reserve wheat for meals
        wheat_reserve = meals_affordable
        actual_eat = must_eat[:meals_affordable]
        for c in actual_eat:
            environment.assign_group(c, "eat")
        # Villagers who can't eat (no wheat) must farm to produce
        cannot_eat = must_eat[meals_affordable:]

        # --- Phase 2: Identify available villagers ---
        available = [c for c in components if c.steps_since_meal < 4] + cannot_eat
        warriors_avail = [c for c in available if c.role == "Warrior"]
        farmers_avail = [c for c in available if c.role == "Farmer"]

        # --- Phase 3: Estimate wheat production this step ---
        # Farmers in village assigned to farm produce 5, warriors produce 2
        # We'll assign most farmers to farm, so estimate generously
        est_produced = len(farmers_avail) * 5 + len(warriors_avail) * 2

        # --- Phase 4: Reserve wheat for NEXT step's meals ---
        # Villagers in village with steps_since_meal >= 3 will need to eat next step
        # Villagers in cave with steps_since_meal >= 4 will come to village next step
        # Villagers arriving from cave this step
        next_step_eaters = 0
        for c in environment.farmers:
            if c.location == "Village" and c.steps_since_meal >= 3:
                next_step_eaters += 1
            elif c.location == "Cave" and c.steps_since_meal >= 3:
                next_step_eaters += 1
        for c in environment.warriors:
            if c.location == "Village" and c.steps_since_meal >= 3:
                next_step_eaters += 1
            elif c.location == "Cave" and c.steps_since_meal >= 3:
                next_step_eaters += 1
        # Also account for villagers in this village who will reach 4 next step
        for c in available:
            if c.steps_since_meal == 3:
                next_step_eaters += 1

        # Available wheat after meals and production, minus next-step reserve
        surplus_wheat = max(0, wheat - meals_affordable + est_produced - next_step_eaters)

        # --- Phase 5: ENDGAME - dump everything if dragon is nearly dead ---
        if dragon_hp <= 15:
            for c in warriors_avail:
                environment.assign_group(c, "cave")
            for c in farmers_avail:
                if c.steps_since_meal <= 3:
                    environment.assign_group(c, "cave")
                else:
                    if wheat > meals_affordable:
                        environment.assign_group(c, "eat")
                    else:
                        environment.assign_group(c, "farm")
            return

        # --- Phase 6: Spawn warriors with surplus wheat ---
        spawned = 0
        if surplus_wheat >= 12 and step < 20:
            # Prefer using farmers for spawning (keep warriors free for attacking)
            pool = farmers_avail[:]
            while len(pool) >= 2 and surplus_wheat >= 12:
                environment.assign_group(pool[0], "spawn warrior")
                environment.assign_group(pool[1], "spawn warrior")
                pool = pool[2:]
                surplus_wheat -= 12
                spawned += 2
            farmers_avail = pool

            # If still surplus and have warriors available, try mixing
            if surplus_wheat >= 12 and len(farmers_avail) >= 1 and len(warriors_avail) >= 1:
                environment.assign_group(farmers_avail[0], "spawn warrior")
                environment.assign_group(warriors_avail[0], "spawn warrior")
                farmers_avail = farmers_avail[1:]
                warriors_avail = warriors_avail[1:]
                spawned += 2
                surplus_wheat -= 12

        # --- Phase 7: Send warriors to cave ASAP ---
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        # Send warriors to cave: aggressively after step 2
        for w in warriors_avail:
            environment.assign_group(w, "cave")
        warriors_avail = []

        # --- Phase 8: Remaining farmers farm ---
        for f in farmers_avail:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # MUST leave cave at steps_since_meal >= 4
            # Travel takes 1 step -> arrive village at steps=5 -> eat next step
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Retreat if dying (not in endgame)
            elif c.hp <= 1 and dragon_hp > 12:
                environment.assign_group(c, "village")
            else:
                # Always attack to prevent dragon regeneration
                environment.assign_group(c, "attack")
```