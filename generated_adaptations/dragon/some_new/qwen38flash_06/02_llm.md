

## Adaptation Strategy

My strategy focuses on three phases:
1. **Build-up phase**: Farm wheat, spawn warriors (best damage dealers), and ensure food security.
2. **Assault phase**: Send warriors to the cave to attack continuously (dragon regenerates 5 HP per non-attacked step, so we must maintain pressure).
3. **Sustained rotation**: Stagger eating so villagers return from cave just in time, maintaining continuous attacking.

Key design decisions:
- Warriors are prioritized for attacking (3 damage vs 1), and for spawning (best ROI for damage).
- Eating threshold in village: `steps_since_meal >= 4` (eat well before starving at 6).
- Eating threshold in cave: `steps_since_meal >= 3` (they need 1 step to travel back, arrive at 4, then eat — safe buffer).
- Keep enough farmers farming to sustain the population (~2 farmers minimum).
- Spawn warriors while wheat reserves allow, capped to avoid over-investment.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        # --- Priority 1: Eat if needed (must eat before 6 steps without meal) ---
        eaters = [c for c in components if c.steps_since_meal >= 4]
        non_eaters = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        # --- Priority 2: Spawn warriors (best damage dealers) ---
        wheat = environment.farm.wheat
        total_pop = len(environment.warriors) + len(environment.farmers)

        # Reserve wheat: current meals + buffer for upcoming meals
        food_reserve = len(eaters) + max(1, total_pop // 6) + 3
        available_wheat = max(0, wheat - food_reserve)

        # How many warrior spawns we can afford and want
        max_warriors = 8  # 8 warriors = 24 dmg/step, ~5 steps to kill
        current_warriors = sum(1 for w in environment.warriors if w.location in ("Village", "Cave"))
        warrior_need = max(0, max_warriors - current_warriors)
        num_w_spawns = min(available_wheat // 12, warrior_need, len(non_eaters) // 2)

        spawn_indices = set()
        for i in range(num_w_spawns):
            idx1, idx2 = i * 2, i * 2 + 1
            if idx2 < len(non_eaters):
                environment.assign_group(non_eaters[idx1], "spawn warrior")
                environment.assign_group(non_eaters[idx2], "spawn warrior")
                spawn_indices.add(idx1)
                spawn_indices.add(idx2)

        # If we can't spawn warriors, consider spawning farmers for economy
        if num_w_spawns == 0 and available_wheat >= 20 and len(non_eaters) >= 2:
            num_f_spawns = min(available_wheat // 10, len(non_eaters) // 2, 1)
            current_farmers = sum(1 for f in environment.farmers if f.location in ("Village", "Cave"))
            if current_farmers < 4:
                for i in range(num_f_spawns):
                    idx1, idx2 = i * 2, i * 2 + 1
                    if idx2 < len(non_eaters):
                        environment.assign_group(non_eaters[idx1], "spawn farmer")
                        environment.assign_group(non_eaters[idx2], "spawn farmer")
                        spawn_indices.add(idx1)
                        spawn_indices.add(idx2)

        # --- Priority 3: Remaining villagers -> farm or cave ---
        remaining = [c for i, c in enumerate(non_eaters) if i not in spawn_indices]
        warriors_r = [c for c in remaining if c.role == "Warrior"]
        farmers_r = [c for c in remaining if c.role == "Farmer"]

        # Farmers: keep enough farming to feed the population
        # Each farming farmer produces 5 wheat; need ~total_pop/6 wheat per step
        # Minimum farmers to sustain food: ceil(total_pop / 30), but at least 2
        min_farming = max(2, (total_pop + 24) // 25)

        for i, c in enumerate(farmers_r):
            if i < min_farming:
                environment.assign_group(c, "farm")
            else:
                # Extra farmers go to cave for minor damage
                environment.assign_group(c, "cave")

        # Warriors: send to cave to attack
        for c in warriors_r:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        # --- Priority 1: Return to village for food ---
        # Need to leave by steps_since_meal=3: travel 1 step (arrive at 4), eat at 4. Safe.
        need_food = [c for c in components if c.steps_since_meal >= 3]
        others = [c for c in components if c.steps_since_meal < 3]

        for c in need_food:
            environment.assign_group(c, "village")

        # --- Priority 2: Everyone else attacks (prevent dragon regeneration) ---
        # Continuous attacking is critical; dragon regens 5 HP per idle step.
        for c in others:
            environment.assign_group(c, "attack")
```