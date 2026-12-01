

Looking at the regression from 67% to 0%, my last attempt was too conservative on spawning (the "future_eaters" reserve was blocking all warrior production). With too few warriors, we can't generate enough simultaneous attackers to outpace dragon regeneration and HP loss.

**Key analysis:**
- Dragon regenerates 5 HP/step when unattacked. We must always have ≥1 attacker.
- Need ~2+ simultaneous attackers to make real progress (6 dmg > 5 regen). This requires 4+ warriors in a cycling pool.
- Each warrior cycle: eat→travel→attack→attack→attack→travel = 6 steps, 3 attacks.
- **Wheat reserve precision:** Only villagers at sm=4 IN CAVE will need wheat next step (they travel, arrive village sm=5, eat). That's the exact future-eater count. Villagers at sm=3 in cave are fine (attack now, leave next, eat the step after).
- **Spawn aggressively** once we have a farming baseline. Use a 3-farmer minimum to keep farming going, but allow 2-farmer spawn when warrior count is dangerously low.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        # Count attackers in cave this step and future eaters (cave dwellers at sm=4
        # who travel to village and MUST eat next step at sm=5).
        cave_attackers = 0
        future_eaters = 0
        for c in environment.warriors + environment.farmers:
            if c.location == "Cave":
                if c.steps_since_meal < 4:
                    cave_attackers += 1
                else:
                    future_eaters += 1  # they'll arrive village sm=5, eat next step

        # Warriors in village: eat if sm>=2 (going to cave at sm>=2 wastes trip)
        warriors_eat = [w for w in warriors if w.steps_since_meal >= 2]
        warriors_cave = [w for w in warriors if w.steps_since_meal < 2]

        # Farmers in village: eat if sm>=4 (critical threshold)
        farmers_eat = [f for f in farmers if f.steps_since_meal >= 4]
        farmers_free = [f for f in farmers if f.steps_since_meal < 4]

        # Sort eaters by urgency (most urgent first)
        all_eaters = sorted(warriors_eat + farmers_eat,
                            key=lambda c: -c.steps_since_meal)

        # Assign eaters, ensuring we keep enough wheat for future_eaters next step
        eat_assigned = []
        could_not_eat = []
        for c in all_eaters:
            # Need at least 1 wheat now, AND we must leave future_eaters in reserve
            if wheat >= 1 and (wheat - 1) >= future_eaters:
                eat_assigned.append(c)
                wheat -= 1
            else:
                could_not_eat.append(c)

        for c in eat_assigned:
            environment.assign_group(c, "eat")

        # Villagers who couldn't eat: send to farm to generate wheat desperately
        # (they'll likely starve a step or two, but at least produce food for others)
        for c in could_not_eat:
            environment.assign_group(c, "farm")

        # Send warriors to cave
        for w in warriors_cave:
            environment.assign_group(w, "cave")

        # Count total warriors in play (alive anywhere)
        total_warriors = sum(1 for w in environment.warriors) + len(warriors)

        # Spawning: aggressive but with safe reserve.
        # Reserve keeps future_eaters wheat available next step.
        # Need 2 farmers + 12 wheat to spawn a warrior.
        # Keep at least 1 farmer for ongoing wheat production unless warrior crisis.
        # Note: spawning consumes wheat THIS step, so check wheat - 12 still covers future_eaters.
        def can_spawn(cost, keep_min_farmers):
            if len(farmers_free) < 2:
                return False
            if wheat < 12:
                return False
            # After this spawn, wheat must still cover future eaters
            if (wheat - 12) < future_eaters:
                return False
            # After consuming 2, at least keep_min_farmers remain for farming
            if (len(farmers_free) - 2) < keep_min_farmers:
                return False
            return True

        while can_spawn(12, 1):
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            wheat -= 12

        # Aggressive: if we have very few warriors, allow spawning down to 0 free farmers
        while total_warriors < 4 and len(farmers_free) >= 2 and wheat >= 12 and (wheat - 12) >= future_eaters:
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            wheat -= 12

        # Emergency attacker: if nobody will attack this step, send a well-fed farmer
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
                # Travel now, arrive village sm=5, eat next step. Safe.
                environment.assign_group(c, "village")
            else:
                # Attack: deal damage AND prevent 5 HP regen
                environment.assign_group(c, "attack")
```