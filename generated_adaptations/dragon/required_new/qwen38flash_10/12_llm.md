

Looking at the failures, the Dragon never gets killed. The core issues are:

1. **Not enough warriors spawned**: Need 4-5 warriors for continuous coverage (with 2 attack steps per 6-step food cycle, need ~5 warriors staggered to ensure at least 1 attacks every step, preventing the 5 HP/step regen).
2. **Spawn timing too slow**: Must spawn warriors in the very first steps.
3. **Warriors not properly staggered**: All sent to cave simultaneously creates synchronized gaps.

**Strategy**:
- Spawn warriors aggressively every step where possible (2 farmers + 12 wheat)
- Warriors in village with sm >= 3 eat first (so they arrive at cave with sm=1, giving 2 clean attack steps before sm=4 forces return)
- Warriors in cave: attack if sm <= 3, leave if sm >= 4
- Farmers primarily farm; only send to cave if desperate
- When total available damage can kill dragon, all-out assault ignoring food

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
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers

        # Count warriors currently in cave that can still attack
        warriors_in_cave = [w for w in environment.warriors if w.location == "Cave"]
        can_attack_in_cave = sum(1 for w in warriors_in_cave if w.steps_since_meal <= 3)
        must_leave_cave = sum(1 for w in warriors_in_cave if w.steps_since_meal >= 4)

        # Check if we need emergency all-out assault
        # Total possible damage this step if everyone attacks
        all_w = [w for w in environment.warriors if w.steps_since_meal <= 3]
        all_f = [f for f in environment.farmers if f.steps_since_meal <= 3]
        total_possible_dmg = len(all_w) * 3 + len(all_f) * 1
        # Add warriors coming from village next step
        warriors_heading = sum(1 for c in components if c.role == "Warrior" and c.steps_since_meal < 4)

        # Emergency: if we can kill dragon this step with all available attackers
        if dragon_hp <= total_possible_dmg and dragon_hp <= 25:
            for c in components:
                if c.role == "Warrior" and c.steps_since_meal < 4:
                    environment.assign_group(c, "cave")
                elif c.role == "Farmer" and c.steps_since_meal < 4:
                    environment.assign_group(c, "cave")
                elif c.steps_since_meal >= 4:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "eat")
            return

        # === Priority 1: Hunger (sm >= 4 MUST eat) ===
        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")

        # === Priority 2: Handle warriors (sm < 4) ===
        remaining = [c for c in components if c.steps_since_meal < 4]
        warriors_r = [c for c in remaining if c.role == "Warrior"]
        farmers_r = [c for c in remaining if c.role == "Farmer"]

        # Warriors with sm == 3: eat now (arrive cave sm=1, attack sm=2,3, leave sm=4)
        # Warriors with sm == 2: eat now (arrive cave sm=0? no... sm will be 3 on arrival, 1 attack)
        # Warriors with sm <= 1: send to cave now (arrive sm=2 or 1, attack sm=2,3 or 1,2,3)
        for c in warriors_r:
            if c.steps_since_meal >= 3:
                # Better to eat now: sm=3 → eat → travel(sm=1) → attack(sm=2,3) → leave(sm=4)
                environment.assign_group(c, "eat")
            else:
                # sm <= 2: send to cave, will have 2+ attack steps
                environment.assign_group(c, "cave")

        # === Priority 3: Farmers - spawn warriors aggressively ===
        # Check if we can and should spawn
        # Reserve minimum wheat for feeding hungry villagers (1 wheat each)
        future_meals_needed = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 3:
                future_meals_needed += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 3 and f.location == "Village":
                future_meals_needed += 1
        food_reserve = max(2, future_meals_needed + 2)
        available_wheat = max(0, wheat - food_reserve)

        # Spawn warriors whenever we have 2 farmers and 12 wheat available
        # Very aggressive early, then continue to build up
        num_warriors_target = 6  # aim for 5-6 warriors for strong continuous coverage
        can_spawn = (available_wheat >= 12 and len(farmers_r) >= 2 and total_warriors < num_warriors_target)

        if can_spawn:
            # Spawn as many as possible (use pairs of farmers)
            n_spawn_pairs = min(available_wheat // 12, len(farmers_r) // 2)
            # Don't spawn if it would leave zero farmers to farm
            if len(farmers_r) - n_spawn_pairs * 2 < 1:
                n_spawn_pairs = max(0, (len(farmers_r) - 1) // 2)

            spawned_count = 0
            for c in farmers_r:
                if spawned_count < n_spawn_pairs * 2:
                    environment.assign_group(c, "spawn warrior")
                    spawned_count += 1
                else:
                    environment.assign_group(c, "farm")
        else:
            for c in farmers_r:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        warriors_here = [c for c in components if c.role == "Warrior"]
        farmers_here = [c for c in components if c.role == "Farmer"]

        # Calculate damage from warriors who can still attack (sm <= 3)
        attackable_warriors = [w for w in warriors_here if w.steps_since_meal <= 3]
        attackable_farmers = [f for f in farmers_here if f.steps_since_meal <= 3]
        potential_dmg = len(attackable_warriors) * 3 + len(attackable_farmers)

        # Count how many will be in cave next step (from village travelers)
        # If nobody attacks this step, dragon regens 5 HP - critical!
        # Check if at least 1 warrior attacks this step
        will_someone_attack = len(attackable_warriors) > 0 or len(attackable_farmers) > 0

        # Emergency: if we can kill dragon with available damage
        if potential_dmg >= dragon_hp and dragon_hp <= 30:
            for c in components:
                if c.steps_since_meal <= 3:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
            return

        # For each component, assign based on hunger and role
        for c in components:
            if c.steps_since_meal >= 4:
                # MUST leave cave - going to village
                environment.assign_group(c, "village")
            elif c.steps_since_meal == 3:
                # One more attack, then next step sm=4 forces return
                if c.role == "Warrior":
                    environment.assign_group(c, "attack")
                else:
                    # Farmers: attack if nobody else will, else go home
                    if not will_someone_attack or len(attackable_warriors) == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
            elif c.steps_since_meal == 2:
                # Can attack this step and next
                environment.assign_group(c, "attack")
            elif c.steps_since_meal <= 1:
                # Fresh, definitely attack
                environment.assign_group(c, "attack")
            else:
                # Shouldn't reach here given sm >= 4 check above
                environment.assign_group(c, "village")
```