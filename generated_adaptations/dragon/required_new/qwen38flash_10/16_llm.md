

Looking at this problem very carefully, I now understand the core math:

**Warrior cycle (6 steps)**: eat(sm=0) → travel cave(sm=1) → attack(sm=1→2) → attack(sm=2→3) → attack(sm=3→4) → travel village(sm=4→5) → eat. This gives **3 attacks per 6 steps** = 50% uptime.

**Key constraint**: At sm≥4 in cave, MUST go to village (otherwise they'll starve). At sm≥3 in village, MUST eat (otherwise they waste a trip).

**Math**: 2 perfectly staggered warriors = 3 dmg/step (no regen), 100/3 ≈ 34 steps. TOO SLOW. Need 4+ warriors for ~6 dmg/step = 17 steps after ramp.

**Strategy**: Immediately send warriors to cave, spawn warriors every step if possible (2 farmers + 12 wheat), farmers farm aggressively, eat at exactly the right time.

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

        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        # Count attackers currently in cave
        cave_warriors = [w for w in environment.warriors if w.location == "Cave"]
        attacking_now = sum(1 for w in cave_warriors if w.steps_since_meal <= 3)

        # Emergency: can we finish dragon with everyone we have?
        total_dmg_available = sum(3 for w in environment.warriors if w.steps_since_meal < 4)
        total_dmg_available += sum(1 for f in environment.farmers if f.steps_since_meal < 4)
        # Add warriors in village that could go to cave next step
        for c in warriors:
            if c.steps_since_meal < 3:
                total_dmg_available += 3

        if dragon_hp <= 15 and total_dmg_available >= dragon_hp:
            # All-out assault - send everyone to cave
            for c in components:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "cave")
            return

        # === Handle warriors ===
        for c in warriors:
            if c.steps_since_meal >= 3:
                # Must eat: sm=3 in village → eat now. 
                # If we send at sm=3, arrives cave sm=4, must leave. Zero attacks.
                environment.assign_group(c, "eat")
            else:
                # sm 0, 1, or 2: send to cave
                # sm=0 → cave sm=1, 3 attacks
                # sm=1 → cave sm=2, 2 attacks  
                # sm=2 → cave sm=3, 1 attack (but prevents regen)
                environment.assign_group(c, "cave")

        # === Handle farmers ===
        # Hungry farmers must eat
        hungry_farmers = [c for c in farmers if c.steps_since_meal >= 4]
        for c in hungry_farmers:
            environment.assign_group(c, "eat")

        # Also farmers at sm=3 should eat to not waste a travel step
        # (but only if not needed for spawning)
        remaining_farmers = [c for c in farmers if c.steps_since_meal < 4]
        
        # Decide spawning: want 5-6 warriors total
        total_w = len(environment.warriors)
        total_f = len(environment.farmers)
        
        # Food reserve for upcoming meals
        meals_needed = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 2:
                meals_needed += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 3:
                meals_needed += 1
        food_reserve = max(2, meals_needed + 1)
        free_wheat = max(0, wheat - food_reserve)

        # Spawn warriors aggressively when we have < 6
        can_spawn = (free_wheat >= 12 and len(remaining_farmers) >= 3 
                     and total_w < 6 and len(hungry_farmers) < len(remaining_farmers))

        if can_spawn:
            # Use exactly 2 farmers to spawn 1 warrior
            environment.assign_group(remaining_farmers[0], "spawn warrior")
            environment.assign_group(remaining_farmers[1], "spawn warrior")
            for c in remaining_farmers[2:]:
                if c.steps_since_meal >= 3:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")
        else:
            for c in remaining_farmers:
                if c.steps_since_meal >= 3:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # At sm >= 4, MUST leave cave (go to village)
        # At sm <= 3, CAN attack
        
        # Check if we can finish dragon this step with available attackers
        available = [c for c in components if c.steps_since_meal <= 3]
        total_dmg = sum(3 if c.role == "Warrior" else 1 for c in available)
        
        if total_dmg >= dragon_hp:
            # Kill shot: everyone available attacks
            for c in components:
                if c.steps_since_meal <= 3:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
            return

        # Normal operation
        for c in components:
            if c.steps_since_meal >= 4:
                # MUST go to village - can't stay another step
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                # Warrior attacks at sm 1, 2, 3
                environment.assign_group(c, "attack")
            else:
                # Farmer: attack only if no warriors attacking (prevent regen)
                warriors_attacking = sum(1 for c2 in available if c2.role == "Warrior")
                if warriors_attacking == 0 or dragon_hp <= 10:
                    environment.assign_group(c, "attack")
                elif c.steps_since_meal >= 3:
                    # Farmer should head back to save HP
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
```