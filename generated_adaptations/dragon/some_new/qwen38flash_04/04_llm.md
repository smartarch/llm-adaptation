

Looking at the failures, I can identify several critical issues:

1. **Eating constraint violations**: My cave logic had a buggy fallback that kept villagers in the cave even when they needed to eat. The threshold should be `steps_since_meal >= 4` for cave villagers to go back (1 step travel + arrive at step 5, eat = fine).

2. **Dragon not killed**: Not enough sustained attacking pressure due to poor warrior rotation and spawning.

3. **Spawning issues**: Not spawning warriors aggressively enough when needed.

Let me redesign with simpler, more robust logic:
- Cave: ALWAYS send back at steps_since_meal >= 4 (no exceptions)
- Village: eat at steps_since_meal >= 4 (safe margin)
- Spawn warriors aggressively, especially when no warriors are attacking
- Keep minimum farmers, maximize warriors in cave

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)
        
        # Count warriors in cave that can attack (steps_since_meal < 4)
        warriors_in_cave_attacking = sum(
            1 for w in environment.warriors
            if w.location == "Cave" and w.steps_since_meal < 4
        )

        # Separate villagers needing to eat (steps_since_meal >= 4)
        need_eat = []
        others = []
        for comp in components:
            if comp.steps_since_meal >= 4:
                need_eat.append(comp)
            else:
                others.append(comp)

        # Priority 1: Those who must eat
        for comp in need_eat:
            environment.assign_group(comp, "eat")

        if not others:
            return

        warriors_here = [c for c in others if c.role == "Warrior"]
        farmers_here = [c for c in others if c.role == "Farmer"]

        # Priority 2: Send warriors to cave (especially if dragon needs killing)
        for w in warriors_here:
            environment.assign_group(w, "cave")

        # Priority 3: Spawn warriors if we're short on attackers
        # Reserve wheat: each villager needs 1 wheat per 6 steps ≈ 1 wheat per 6 steps
        # Keep enough for meals, spend rest on spawning
        meal_reserve = total_villagers  # 1 meal buffer per villager
        wheat_available_for_spawn = max(0, wheat - meal_reserve)

        # How many warriors do we want attacking? Aim for at least 3-4
        target_attackers = 4
        current_attackers = warriors_in_cave_attacking
        # Warriors in village heading to cave will arrive next step
        current_attackers += len(warriors_here)
        missing_attackers = max(0, target_attackers - current_attackers)

        # Determine how many warrior spawns we can afford
        max_warrior_spawns = wheat_available_for_spawn // 12
        # Need 2 farmers per spawn
        max_spawn_pairs = len(farmers_here) // 2
        # Don't leave fewer than 1 farmer (need someone to farm)
        max_farming = max(1, len(farmers_here) - max_spawn_pairs * 2)
        actual_pairs = min(max_spawn_pairs, max_warrior_spawns)

        # If we urgently need attackers, prioritize spawning warriors over farming
        # but always keep at least 1 farmer
        if missing_attackers > 0 and len(farmers_here) >= 2:
            actual_pairs = max(1, min(len(farmers_here) // 2, max_warrior_spawns))
            actual_pairs = min(actual_pairs, len(farmers_here) // 2)
            # Keep at least 1 farmer farming
            if len(farmers_here) - actual_pairs * 2 < 1:
                actual_pairs = max(0, (len(farmers_here) - 1) // 2)

        # Also spawn farmers if very few villagers (for food sustainability)
        # But prioritize warriors when dragon is alive
        spawn_warrior_farmers = farmers_here[:actual_pairs * 2] if actual_pairs > 0 else []
        remaining_farmers = farmers_here[actual_pairs * 2:]

        # Assign spawn warriors
        for i, comp in enumerate(spawn_warrior_farmers):
            environment.assign_group(comp, "spawn warrior")

        # Assign remaining farmers to farm
        for comp in remaining_farmers:
            environment.assign_group(comp, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for comp in components:
            # MUST go to village if steps_since_meal >= 4
            # (travel takes 1 step, arrive with ssm=5, eat next step at ssm=5 → OK)
            if comp.steps_since_meal >= 4:
                environment.assign_group(comp, "village")
            elif dragon_hp > 0:
                environment.assign_group(comp, "attack")
            else:
                # Dragon dead or dying, stay in cave (game should be over)
                environment.assign_group(comp, "cave")
```