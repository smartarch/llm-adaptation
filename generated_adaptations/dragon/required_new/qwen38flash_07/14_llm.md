

Looking at the failures, the dragon isn't being killed. Key issues I've identified:

1. **Warriors eating too frequently** (sm≥2) wastes attacks - they should use the full 6-step cycle (sm≥3 to eat, sm≤2 to go cave)
2. **Emergency attackers at wrong sm threshold** - farmers at sm≥2 going to cave will starve during travel
3. **Not aggressive enough with spawning** - need 4+ warriors for continuous coverage
4. **Wheat reservation for upcoming eaters from cave** not considered

**Correct warrior cycle (threshold sm=3 in village, sm=4 in cave):**
- Eat(0) → Travel(1) → Attack(2) → Attack(3) → Attack(4) → Travel(5) → Eat = 3 attacks per 6 steps
- With 4 properly staggered warriors: always ≥1 attacker → no dragon regen → 6 dmg/step → kill in ~17 steps

**Farmer emergency attacker cycle (sm≤2):**
- Travel(1) → Attack(2,3) → Travel(4) → Eat = safe, 2 attacks

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors_v = [c for c in components if c.role == "Warrior"]
        farmers_v = [c for c in components if c.role == "Farmer"]

        # Warriors in cave who will attack THIS step (sm < 4)
        cave_attackers = 0
        cave_returners = 0
        for w in environment.warriors:
            if w.location == "Cave":
                if w.steps_since_meal < 4:
                    cave_attackers += 1
                else:
                    cave_returners += 1
        for f in environment.farmers:
            if f.location == "Cave":
                if f.steps_since_meal < 4:
                    cave_attackers += 1
                else:
                    cave_returners += 1

        # Warriors: eat at sm >= 3, go to cave at sm <= 2
        warriors_eat = [w for w in warriors_v if w.steps_since_meal >= 3]
        warriors_cave = [w for w in warriors_v if w.steps_since_meal < 3]

        # Farmers: eat at sm >= 4, available at sm < 4
        farmers_eat = [f for f in farmers_v if f.steps_since_meal >= 4]
        farmers_free = [f for f in farmers_v if f.steps_since_meal < 4]

        # Assign eaters, checking wheat availability
        all_eaters = sorted(warriors_eat + farmers_eat,
                            key=lambda c: -c.steps_since_meal)
        wheat_left = wheat
        assigned_eat = set()

        for c in all_eaters:
            if wheat_left >= 1:
                environment.assign_group(c, "eat")
                wheat_left -= 1
                assigned_eat.add(c)
            else:
                # No wheat! Send to farm to produce wheat desperately
                environment.assign_group(c, "farm")

        # Warriors to cave
        for w in warriors_cave:
            environment.assign_group(w, "cave")

        # Aggressive warrior spawning: need >=3 farmers, 12 wheat, keep 1 farming
        while len(farmers_free) >= 3 and wheat_left >= 12:
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            wheat_left -= 12

        # Emergency farmer attacker: if NOBODY attacks this step, send a farmer now
        # (farmer won't attack THIS step either, but arrives next step)
        # Better: ensure warriors are cycling to avoid this. If it still happens,
        # send farmer to prevent future regen gaps.
        total_attackers_this_step = cave_attackers
        # Warriors sent to cave from village will arrive NEXT step
        # If cave_attackers == 0, send a farmer to cave for next-step coverage
        if cave_attackers == 0 and len(warriors_cave) == 0 and len(farmers_free) > 0:
            farmers_free.sort(key=lambda f: f.steps_since_meal)
            if farmers_free[0].steps_since_meal <= 1:
                environment.assign_group(farmers_free[0], "cave")
                farmers_free = farmers_free[1:]

        # Remaining farmers farm
        for f in farmers_free:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                # Must leave to eat. Arrives village at sm=5, eats next step. Safe.
                environment.assign_group(c, "village")
            else:
                # Attack: deal damage AND prevent 5 HP regen
                environment.assign_group(c, "attack")
```