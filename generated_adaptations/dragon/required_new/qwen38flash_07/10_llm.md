

Looking at the failures, there are two issues:
1. **Starvation** - A villager reached sm=6. The bug is sending people to cave when they'll starve during travel+stay.
2. **Dragon not killed** - Not enough sustained damage output due to gaps in attack coverage.

Key insights for the fix:
- Warriors in village at sm≥3 can't get useful attacks (arrive cave sm=4, must leave immediately), so they should eat instead
- Warriors in cave must leave at sm≥4 (arrive village sm=5, eat safely)
- Farmers sent to cave as emergency attackers must have sm≤2 (otherwise they'll starve)
- Must have at least 1 attacker every step to prevent 5 HP regen - send emergency farmer if all warriors are cycling
- Aggressive warrior spawning early is critical to build up damage output

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors_village = [c for c in components if c.role == "Warrior"]
        farmers_village = [c for c in components if c.role == "Farmer"]

        # Warriors already in cave attack THIS step
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # --- Warrior assignment ---
        # sm >= 3: eat (can't get useful attacks from cave trip)
        # sm <= 2: send to cave
        warriors_eat = [w for w in warriors_village if w.steps_since_meal >= 3]
        warriors_to_cave = [w for w in warriors_village if w.steps_since_meal < 3]

        # --- Farmer assignment ---
        # sm >= 4: must eat (one more step without eating risks starvation)
        # sm < 4: available for farming/spawning/emergency attack
        farmers_eat = [f for f in farmers_village if f.steps_since_meal >= 4]
        farmers_available = [f for f in farmers_village if f.steps_since_meal < 4]

        # Assign those who must eat
        for w in warriors_eat:
            environment.assign_group(w, "eat")
        for f in farmers_eat:
            environment.assign_group(f, "eat")

        # Warriors to cave
        for w in warriors_to_cave:
            environment.assign_group(w, "cave")

        # --- Spawning ---
        # Reserve wheat for eaters (each needs 1 next step)
        reserve = len(warriors_eat) + len(farmers_eat)
        spare_wheat = wheat - reserve

        # Aggressively spawn warriors: need 3+ farmers available, keep 1 to farm
        if len(farmers_available) >= 3 and spare_wheat >= 12:
            environment.assign_group(farmers_available[0], "spawn warrior")
            environment.assign_group(farmers_available[1], "spawn warrior")
            farmers_available = farmers_available[2:]
            spare_wheat -= 12
        elif len(farmers_available) >= 2 and spare_wheat >= 12 and len(environment.warriors) == 0:
            # Critical: no warriors exist, must spawn
            environment.assign_group(farmers_available[0], "spawn warrior")
            environment.assign_group(farmers_available[1], "spawn warrior")
            farmers_available = farmers_available[2:]
            spare_wheat -= 12
        elif len(farmers_available) >= 2 and spare_wheat >= 12 and len(environment.warriors) < 3 and len(warriors_village) + warriors_in_cave < 3:
            # Few warriors, keep building up
            environment.assign_group(farmers_available[0], "spawn warrior")
            environment.assign_group(farmers_available[1], "spawn warrior")
            farmers_available = farmers_available[2:]
            spare_wheat -= 12

        # --- Emergency attacker ---
        # If no warrior will attack this step or next, send a farmer to cave
        # Warriors in cave attack THIS step. Warriors to_cave arrive NEXT step.
        # If warriors_in_cave == 0 and len(warriors_to_cave) == 0, there's a gap.
        # Send a farmer (sm <= 2 so they arrive at cave sm <= 3, can attack, come back safely).
        if warriors_in_cave == 0 and len(warriors_to_cave) == 0:
            safe_emergency = [f for f in farmers_available if f.steps_since_meal <= 2]
            if safe_emergency:
                environment.assign_group(safe_emergency[0], "cave")
                farmers_available = [f for f in farmers_available if f is not safe_emergency[0]]

        # --- Remaining farmers farm ---
        for f in farmers_available:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                # Must return to village. Will arrive at sm=5, eat next step. Safe.
                environment.assign_group(c, "village")
            else:
                # Attack to deal damage and prevent regeneration
                environment.assign_group(c, "attack")
```