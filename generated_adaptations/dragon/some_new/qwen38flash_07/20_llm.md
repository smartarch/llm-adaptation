

Looking at the test failures, I see three distinct issues:

1. **"Not enough wheat for a meal"**: My spawning was consuming wheat that was needed for mandatory meals. I need to enforce `total_eats + total_spawn_cost <= wheat` before making any assignments.
2. **"Components not assigned"**: When spawning fails due to wheat shortage, the components weren't assigned anywhere. I need to track remaining wheat carefully.
3. **Dragon not killed / Warriors disappearing**: Not spawning enough warriors, and the `total_villagers < 5` condition was too strict for spawning.

**Strategy:**
- Track a `wheat_budget` that starts at `environment.farm.wheat` and is decremented for each eat/spawn
- Process in strict priority: mandatory eat (sc≥5) → eat (sc=4) → optional eat (sc=3) → warriors go cave → farmers spawn or farm
- Spawning only when `wheat_budget >= 12 + upcoming_meal_reserve`
- In cave: sc≥4 → village (hard rule), sc≤3 → attack
- Spawn aggressively from farmer pairs when total warriors < 5 or no warriors in cave

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_w = len(environment.warriors)
        total_f = len(environment.farmers)
        total_v = total_w + total_f
        cave_w = sum(1 for w in environment.warriors if w.location == "Cave")

        # Categorize all components by urgency
        mandatory_eat = []  # sc >= 4: must eat soon
        opt_eat = []        # sc == 3: should eat to reset cycle
        warriors_go = []    # sc <= 2 warriors: go to cave
        farmers_work = []   # sc <= 2 farmers: farm or spawn

        for c in components:
            sc = c.steps_since_meal
            if sc >= 4:
                mandatory_eat.append(c)
            elif sc == 3:
                opt_eat.append(c)
            elif c.role == "Warrior":
                warriors_go.append(c)
            else:
                farmers_work.append(c)

        # Track wheat budget: starts at current wheat, decremented by eats and spawns
        budget = wheat

        # Priority 1: Mandatory eaters (sc >= 4)
        # sc=5: MUST eat now (sc=6 = starving next step)
        # sc=4: eat now (ideal), or farm and eat at sc=5 next step
        for c in mandatory_eat:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # Priority 2: Optional eaters (sc == 3)
        # Warriors: eat to reset, get full 3-attack cycle
        # Farmers: eat to avoid sc=4 pressure
        for c in opt_eat:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
            elif c.role == "Warrior":
                # Can't eat, go to cave (arrives sc=4, must leave immediately)
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Priority 3: Warriors at sc 0-2 go to cave
        for c in warriors_go:
            environment.assign_group(c, "cave")

        # Priority 4: Farmers at sc 0-2: spawn warrior or farm
        # Estimate upcoming meal needs: ~total_villagers/3 meals per step
        # (each villager eats 1 per 6 steps, but they cluster)
        upcoming_meal_reserve = max(2, total_v // 3)

        spawn_pool = []
        farm_pool = list(farmers_work)

        # Aggressive spawning when needed
        need_warriors = (total_w < 5) or (cave_w < 1) or (total_v < 5)

        while len(farm_pool) >= 2 and need_warriors and budget >= 12 + upcoming_meal_reserve:
            # If total >= 5 villagers, keep at least 2 for farming
            if total_v >= 5 and len(farm_pool) <= 2:
                break
            # Don't over-spawn beyond 5 total warriors
            projected_w = total_w + len(spawn_pool) // 2
            if projected_w >= 5:
                break
            spawn_pool.append(farm_pool.pop(0))
            spawn_pool.append(farm_pool.pop(0))
            budget -= 12
            projected_w = total_w + len(spawn_pool) // 2
            need_warriors = (projected_w < 5) or (cave_w < 1)

        for c in farm_pool:
            environment.assign_group(c, "farm")
        for c in spawn_pool:
            environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```