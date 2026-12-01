

Looking at the history, my original simple 100% version worked reliably. The complexity I added (endgame pushes, emergency farmer deployment, s_m=3 handling) introduced bugs. Let me restore the proven simple logic and only add minimal handling for the optional constraint (spawn instead of farm when < 5 villagers with sufficient wheat).

The key insight: keep it simple. The pipeline of "spawn farmers → spawn warriors → warriors go to cave → return at s_m=4 → eat → return" is the engine. Don't over-tune it.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)

        # 1. Must eat: s_m >= 4 (travel arrives village at s_m=5, eat safely)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # 2. Spawn villagers
        target_warriors = 10
        meal_reserve = total_villagers + 2
        avail_wheat = wheat - meal_reserve

        if total_villagers < 5 and len(farmers_here) >= 2:
            # Build phase: spawn instead of farm
            if avail_wheat >= 12:
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]
            elif avail_wheat >= 10:
                environment.assign_group(farmers_here[0], "spawn farmer")
                environment.assign_group(farmers_here[1], "spawn farmer")
                farmers_here = farmers_here[2:]
        elif num_warriors < target_warriors and len(farmers_here) >= 3 and avail_wheat >= 12:
            # Spawn warriors, keep at least 1 farmer farming
            max_pairs = (len(farmers_here) - 1) // 2
            affordable = avail_wheat // 12
            pairs = min(max_pairs, affordable)
            for _ in range(pairs):
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]

        # 3. Send warriors to cave if fresh enough to get attacks in
        # s_m=0 arrives at s_m=1: attacks 1,2,3 (leaves at 4) → 3 attacks
        # s_m=1 arrives at s_m=2: attacks 2,3 → 2 attacks
        # s_m=2 arrives at s_m=3: attacks 3 → 1 attack
        for c in warriors_here:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # 4. Everyone else farms (produces wheat for spawning + meals)
        for c in farmers_here:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Those who must eat next: leave now (travel: s_m+1, arrive village, eat)
        # s_m=4 → after travel s_m=5 → eat at s_m=5 (still < 6, safe)
        # s_m=5 → after travel s_m=6 → STARVED. Must leave at s_m=4 earliest.
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```