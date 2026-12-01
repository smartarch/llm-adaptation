

Looking at this problem, I need to design an adaptation strategy that:
1. Builds up a warrior force efficiently (farm + spawn phase)
2. Once sufficient warriors exist, launches a sustained attack (since dragon regenerates 5 HP/step after first attack if not attacked)
3. Manages the eat/move/attack rotation to prevent starvation
4. Prioritizes feeding based on hunger urgency

**Key strategic insights:**
- Attack before first hit: dragon doesn't regen before first attack, but MUST attack every step after (or lose 5 HP/step progress)
- Warriors can safely attack ~4 steps after eating (steps_since_meal goes 1→5), then must rotate back
- Farmers produce 5 wheat (vs 2 for warriors), so they should primarily farm
- Need ~8-10 warriors to kill dragon in ~4 steps before rotation is needed
- Priority: eat > (attack or spawn) > farm

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")
        total_warriors = len(all_warriors)

        # Determine if attack phase is active
        # Start attacking once we have enough warriors to kill dragon before starvation kicks in
        should_start_attack = (total_warriors >= 8 and warriors_in_cave == 0 and dragon_hp > 0)
        attack_active = (warriors_in_cave > 0) or should_start_attack

        # Sort by hunger urgency (most hungry first for eating)
        sorted_components = sorted(components, key=lambda c: -c.steps_since_meal)

        # Phase 1: Assign eaters (highest priority)
        eat_assigned_ids = set()
        available_wheat = wheat

        for c in sorted_components:
            if c.steps_since_meal >= 4 and available_wheat > 0:
                environment.assign_group(c, "eat")
                eat_assigned_ids.add(id(c))
                available_wheat -= 1

        # Remaining unassigned components
        remaining = [c for c in components if id(c) not in eat_assigned_ids]
        remaining_warriors = [c for c in remaining if c.role == "Warrior"]
        remaining_farmers = [c for c in remaining if c.role == "Farmer"]

        if not attack_active:
            # === BUILD PHASE ===
            # Spawn warriors: need 2 villagers per warrior + 12 wheat each
            # Keep some farmers for food production
            min_farmers_farming = max(1, min(3, len(all_farmers)))
            spawn_pool_farmers = remaining_farmers[min_farmers_farming:]
            # Warriors can also be spawn candidates in early game
            spawn_pool = spawn_pool_farmers + remaining_warriors

            # Calculate how many we can spawn (leave wheat for next step eating)
            reserved_wheat = len(remaining)  # 1 per villager for next step meals
            usable_wheat = max(0, available_wheat - reserved_wheat)
            num_to_spawn = min(len(spawn_pool) // 2, usable_wheat // 12)
            num_to_spawn = max(0, min(num_to_spawn, 3))  # Cap at 3 per step

            spawn_components = set(id(c) for c in spawn_pool[:num_to_spawn * 2])
            for c in spawn_pool[:num_to_spawn * 2]:
                environment.assign_group(c, "spawn warrior")

            # Everyone else farms
            for c in remaining_warriors:
                if id(c) not in spawn_components:
                    environment.assign_group(c, "farm")
            for c in remaining_farmers:
                if id(c) not in spawn_components:
                    environment.assign_group(c, "farm")
        else:
            # === ATTACK PHASE ===
            # Send all available warriors to cave (they'll attack once arrived)
            for c in remaining_warriors:
                environment.assign_group(c, "cave")

            # Farmers stay to produce wheat (feeding is critical during sustained attack)
            for c in remaining_farmers:
                environment.assign_group(c, "farm")

            # If dragon is nearly dead, throw farmers in for the kill (1 dmg each)
            if dragon_hp <= 5:
                for c in remaining_farmers:
                    environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 5:
                # Too hungry, must return to village to eat
                # Moving takes 1 step, arrive with s_m=6, eat immediately
                environment.assign_group(c, "village")
            elif dragon_hp <= 5:
                # Dragon nearly dead, everyone attacks
                environment.assign_group(c, "attack")
            else:
                # Normal operation: attack the dragon
                environment.assign_group(c, "attack")
```

**Strategy Summary:**
- **Build Phase** (early steps): Farmers farm aggressively to produce wheat. Use surplus wheat + pairs of villagers to spawn warriors. Warriors also farm during this phase. Minimize premature attacks since the dragon regenerates 5 HP/step after first hit if not continuously attacked.
- **Attack Trigger**: Once ≥8 warriors exist, launch a sustained assault. 8 warriors × 3 damage = 24 HP/step, killing the 100 HP dragon in ~4-5 steps.
- **Attack Phase**: All available warriors stream to the cave to attack every step. Farmers remain in the village producing wheat to feed the rotating warriors.
- **Rotation Management**: Warriors in the cave with `steps_since_meal ≥ 5` return to the village. Warriors in the village with `steps_since_meal ≥ 4` eat. This creates a natural ~7-step cycle (eat → move → attack×4 → move → eat) preventing starvation.
- **Emergency**: If dragon HP ≤ 5, even farmers are sent to the cave for finishing blows.