

Looking at the failures, I need to:
1. **Fix the optional constraint**: When pop < 5 and there are 2+ free farmers with enough wheat, they must be in a spawn group (not farming).
2. **Reduce steps to win**: The main issue is that warriors sync up their eat cycles, creating gaps where the dragon regenerates. I need to:
   - Never let warriors farm (always eat→cave→attack→return→eat)
   - Keep farming to just 1-2 farmers
   - Spawn warriors much more aggressively
   - Lower wheat reserves to enable faster spawning

The key insight is: a warrior sent to cave at counter=0 gets 3 attack steps per 6-step cycle. With good stagger of 5+ warriors, 2-3 always attack, dealing 6-9 damage/step with no regen gaps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        total_pop = len(environment.warriors) + len(environment.farmers)
        wheat = environment.farm.wheat

        # Priority 1: Eat if needed (counter >= 4 means must eat to stay < 6)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        non_eaters = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        remaining = list(non_eaters)

        # Priority 2: Spawn aggressively when pop < 5
        # Optional constraint: when < 5 villagers, 2 free farmers should spawn not farm
        if total_pop < 5 and len(remaining) >= 2:
            reserve = max(total_pop, 1) + len(eaters)
            available = wheat - reserve
            if available >= 12:
                # Prefer using farmers to spawn warriors
                farmers_in_rem = [c for c in remaining if c.role == "Farmer"]
                if len(farmers_in_rem) >= 2:
                    environment.assign_group(farmers_in_rem[0], "spawn warrior")
                    environment.assign_group(farmers_in_rem[1], "spawn warrior")
                    remaining.remove(farmers_in_rem[0])
                    remaining.remove(farmers_in_rem[1])
                else:
                    environment.assign_group(remaining[0], "spawn warrior")
                    environment.assign_group(remaining[1], "spawn warrior")
                    remaining = remaining[2:]
            elif available >= 10:
                farmers_in_rem = [c for c in remaining if c.role == "Farmer"]
                if len(farmers_in_rem) >= 2:
                    environment.assign_group(farmers_in_rem[0], "spawn farmer")
                    environment.assign_group(farmers_in_rem[1], "spawn farmer")
                    remaining.remove(farmers_in_rem[0])
                    remaining.remove(farmers_in_rem[1])
                else:
                    environment.assign_group(remaining[0], "spawn farmer")
                    environment.assign_group(remaining[1], "spawn farmer")
                    remaining = remaining[2:]
            # If we still have 2+ and can afford farmer spawn, do it
            elif len(remaining) >= 2 and wheat - reserve >= 10:
                environment.assign_group(remaining[0], "spawn farmer")
                environment.assign_group(remaining[1], "spawn farmer")
                remaining = remaining[2:]

        # Priority 3: Additional warrior spawning when pop >= 5
        warriors_total = len(environment.warriors)
        reserve2 = total_pop + len(eaters) + 2
        avail2 = max(0, wheat - reserve2)
        if avail2 >= 12 and warriors_total < 10 and len(remaining) >= 2:
            w_rem = [c for c in remaining if c.role == "Warrior"]
            if len(w_rem) >= 2:
                environment.assign_group(w_rem[0], "spawn warrior")
                environment.assign_group(w_rem[1], "spawn warrior")
                remaining.remove(w_rem[0])
                remaining.remove(w_rem[1])
            elif len(remaining) >= 2:
                # Use a farmer + warrior or two farmers to spawn warrior
                environment.assign_group(remaining[0], "spawn warrior")
                environment.assign_group(remaining[1], "spawn warrior")
                remaining = remaining[2:]

        # Priority 4: Minimum farming (only 1-2 farmers need to farm)
        farmers_r = [c for c in remaining if c.role == "Farmer"]
        warriors_r = [c for c in remaining if c.role == "Warrior"]

        min_farm = 2 if total_pop <= 10 else 1
        min_farm = min(min_farm, len(farmers_r))

        for i, c in enumerate(farmers_r):
            if i < min_farm:
                environment.assign_group(c, "