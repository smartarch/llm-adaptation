

Looking at the failures, my previous implementation was completely broken (0% win rate). The core issues were:
1. Spawning logic was too restrictive and had bugs (e.g., only checked farmers but didn't handle cases where all free villagers are warriors)
2. Warriors at counter 3 were assigned to "farm" which wastes them
3. The overall logic was too complex and fragile

Let me write a completely clean, simple, and robust solution:
- **Simple cycling**: Warriors go to cave at counter 0-1, attack, return at counter 4, eat at counter 5
- **Aggressive spawning**: Always spawn if pop < 5 and 2+ free villagers available
- **Minimal farming**: 2 farmers produce 10 wheat/step, more than enough to sustain
- **All non-farmers attack**: Even extra farmers go to cave (1 dmg prevents 5 regen)

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        total_pop = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)
        wheat = environment.farm.wheat

        # --- MUST EAT: counter >= 4 (arrive from cave at 4-5, eat to reset) ---
        eat_set = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                eat_set.add(id(c))

        # Free = not eating this step
        free = [c for c in components if id(c) not in eat_set]

        # --- SPAWN: Always try if possible, especially early ---
        # Use 1 meal per villager as reserve (per optional constraint)
        spawn_count = 0
        spawn_set = set()

        # How many warriors do we want? More is better for faster kill.
        target_warriors = 8
        want_warriors = num_warriors < target_warriors
        # MUST spawn warrior if none exist
        urgent_warrior = num_warriors == 0

        if len(free) >= 2:
            available_for_spawn = [c for c in free if id(c) not in spawn_set]

            if total_pop < 5 or urgent_warrior or (want_warriors and wheat >= total_pop + 12):
                # Check if we can afford a warrior spawn
                needed_wheat = total_pop + 12  # reserve + spawn cost
                if wheat >= needed_wheat and len(available_for_spawn) >= 2:
                    environment.assign_group(available_for_spawn[0], "spawn warrior")
                    environment.assign_group(available_for_spawn[1], "spawn warrior")
                    spawn_set.add(id(available_for_spawn[0]))
                    spawn_set.add(id(available_for_spawn[1]))
                    spawn_count = 2

        if len(free) >= 2 and spawn_count < 2:
            available_for_spawn = [c for c in free if id(c) not in spawn_set]
            if len(available_for_spawn) >= 2 and wheat >= total_pop + 10:
                # Try farmer spawn for economy boost
                farmer_cands = [c for c in available_for_spawn if c.role == "Farmer"]
                if len(farmer_cands) >= 2 and total_pop < 5:
                    environment.assign_group(farmer_cands[0], "spawn farmer")
                    environment.assign_group(farmer_cands[1], "spawn farmer")
                    spawn_set.add(id(farmer_cands[0]))
                    spawn_set.add(id(farmer_cands[1]))
                    spawn_count = 2

        # Remaining = not eating, not spawning
        remaining = [c for c in free if id(c) not in spawn_set]

        # --- Assign remaining villagers ---
        # counter 3: can't go to cave usefully (arrive at 4, must leave immediately). Stay and farm.
        # counter 0-2: can go to cave and attack at least once.
        # counter >= 4: already handled (eating)

        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        # Warriors: counter <= 2 → cave. counter 3 → farm (eat next step)
        for c in warriors:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                # counter == 3, will eat next step
                environment.assign_group(c, "farm")

        # Farmers: need minimum farming to produce wheat for food + spawning
        # 2 farmers × 5 wheat = 10/step. Need ~1-2 wheat/step for food + occasional spawning
        min_farmers_farming = 2
        farmers_for_cave = []
        farmers_for_farm = []

        for i, c in enumerate(farmers):
            if i < min_farmers_farming:
                farmers_for_farm.append(c)
            elif c.steps_since_meal <= 2:
                farmers_for_cave.append(c)
            else:
                farmers_for_farm.append(c)  # counter 3, stay in village

        for c in farmers_for_farm:
            environment.assign_group(c, "farm")
        for c in farmers_for_cave:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # --- MUST RETURN: counter >= 4 (arrive village at 5, eat. Don't reach 6!) ---
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")

        # --- ATTACK: everyone else attacks to prevent regen (5 HP/step) ---
        for c in components:
            if c.steps_since_meal < 4:
                environment.assign_group(c, "attack")
```