

Looking at the failures, I have two critical bugs:

1. **Wheat checking**: I used an estimated `surplus_wheat` instead of tracking actual remaining wheat after each assignment
2. **Unassigned components**: When farmers are used for spawning, they need to be tracked as assigned

The game validates `environment.farm.wheat` at assignment time. Each "eat" costs 1 wheat, each "spawn warrior" costs 12. I must subtract from a running budget.

**Strategy redesign:**
- With 3 warriors perfectly staggered, every step has at least 1 attack → dragon NEVER regenerates
- Each warrior cycle: 4 attacks + travel + eat + travel = 7 steps, staggered by ~3 steps each
- 3 warriors × 4 attacks per 7 steps = ~5.1 damage/step → kills 100 HP in ~20 steps after coverage achieved
- Buildup: ~6 steps to get 3 warriors into staggered attack positions
- Farmers farm exclusively to fuel wheat production; spawn warriors with surplus wheat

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
        assigned = set()

        # --- Handle eating first (wheat check against actual budget) ---
        for c in components:
            if c.steps_since_meal >= 4 and wheat >= 1:
                environment.assign_group(c, "eat")
                wheat -= 1
                assigned.add(c)

        # Available = everything not yet assigned
        available = [c for c in components if c not in assigned]

        if not available:
            return

        warriors = [c for c in available if c.role == "Warrior"]
        farmers = [c for c in available if c.role == "Farmer"]

        # --- Endgame: dump everyone into cave ---
        if dragon_hp <= 15:
            for c in warriors + farmers:
                if c.steps_since_meal >= 4 and wheat >= 1:
                    environment.assign_group(c, "eat")
                    wheat -= 1
                else:
                    environment.assign_group(c, "cave")
                assigned.add(c)
            # catch-all
            for c in components:
                if c not in assigned:
                    environment.assign_group(c, "farm")
                    assigned.add(c)
            return

        # --- Spawn warriors with remaining wheat ---
        # Count how many villagers will need to eat soon (reserve wheat)
        upcoming_meals = 0
        for c in environment.warriors:
            if c.steps_since_meal >= 3:
                upcoming_meals += 1
        for c in environment.farmers:
            if c.steps_since_meal >= 3:
                upcoming_meals += 1
        for c in available:
            if c.steps_since_meal >= 3:
                upcoming_meals += 1

        spawn_budget = max(0, wheat - upcoming_meals)

        # Prefer using 2 farmers to spawn (keeps warriors free for attack)
        while spawn_budget >= 12 and len(farmers) >= 2:
            environment.assign_group(farmers[0], "spawn warrior")
            environment.assign_group(farmers[1], "spawn warrior")
            assigned.add(farmers[0])
            assigned.add(farmers[1])
            spawn_budget -= 12
            farmers = farmers[2:]

        # If still budget and only warriors left (rare), use warriors
        while spawn_budget >= 12 and len(warriors) >= 2:
            environment.assign_group(warriors[0], "spawn warrior")
            environment.assign_group(warriors[1], "spawn warrior")
            assigned.add(warriors[0])
            assigned.add(warriors[1])
            spawn_budget -= 12
            warriors = warriors[2:]

        # --- Send all remaining warriors to cave immediately ---
        for w in warriors:
            environment.assign_group(w, "cave")
            assigned.add(w)
        warriors = []

        # --- All remaining farmers farm ---
        for f in farmers:
            environment.assign_group(f, "farm")
            assigned.add(f)
        farmers = []

        # --- Catch-all: assign any unassigned component ---
        for c in components:
            if c not in assigned:
                if c.steps_since_meal >= 4 and wheat >= 1:
                    environment.assign_group(c, "eat")
                    wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                assigned.add(c)

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Must leave cave at steps_since_meal >= 4
            # (travel 1 step → arrive village at steps=5 → eat that step)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP and not endgame: retreat
            elif c.hp <= 1 and dragon_hp > 10:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```