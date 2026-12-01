

Looking at the failures, there are two issues:

1. **Hunger violation**: Warriors at `sm >= 4` in cave must immediately go to village. My code wasn't enforcing this strictly enough.
2. **Dragon never dies**: With 2 warriors at 3 dmg/step, it takes 34 steps > 30. Need to aggressively spawn a 3rd+ warrior and ensure staggered coverage.

**Key fix for hunger**: `sm >= 4` → MUST leave cave / MUST eat. No exceptions.
**Key fix for winning**: Spawn warriors ASAP to get 3+ for staggered continuous attack (~4.5 dmg/step net, killing in ~23 steps + ramp-up).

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

        warriors_v = [c for c in components if c.role == "Warrior"]
        farmers_v = [c for c in components if c.role == "Farmer"]

        # === HARD CONSTRAINT: eat if sm >= 4 ===
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")

        remaining = [c for c in components if c.steps_since_meal < 4]
        if not remaining:
            return

        warriors_r = [c for c in remaining if c.role == "Warrior"]
        farmers_r = [c for c in remaining if c.role == "Farmer"]

        # Warriors with sm >= 3 in village should eat now for efficiency
        # (arriving at cave with sm=4 would force immediate return = wasted)
        warriors_to_eat = []
        warriors_to_cave = []
        for c in warriors_r:
            if c.steps_since_meal >= 3:
                warriors_to_eat.append(c)
            else:
                warriors_to_cave.append(c)

        for c in warriors_to_eat:
            environment.assign_group(c, "eat")
        for c in warriors_to_cave:
            environment.assign_group(c, "cave")

        # Farmers: decide spawn vs farm
        # Count total warriors to plan aggression
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers

        # Reserve wheat for upcoming meals
        meals_needed = sum(1 for f in environment.farmers if f.location == "Village" and f.steps_since_meal >= 2) + \
                       sum(1 for w in environment.warriors if w.location == "Village" and w.steps_since_meal >= 2)
        food_reserve = max(4, meals_needed + 3)
        available_wheat = max(0, wheat - food_reserve)

        # Aggressive warrior spawning: want at least 4-5 warriors
        max_warriors_target = 5
        can_spawn = (available_wheat >= 12 and len(farmers_r) >= 4 and total_warriors < max_warriors_target)

        # In very early game with plenty of wheat, be even more aggressive
        if step <= 5 and available_wheat >= 12 and len(farmers_r) >= 4:
            can_spawn = True

        if can_spawn:
            # Use pairs of farmers to spawn warriors
            n_spawns = min(available_wheat // 12, len(farmers_r) // 2)
            # Don't spawn if it would leave too few farmers to farm
            n_spawns = min(n_spawns, max(0, (len(farmers_r) - 2) // 2))
            # Ensure at least 1 spawn if conditions are met
            if n_spawns == 0 and available_wheat >= 12 and len(farmers_r) >= 4:
                n_spawns = 1

            spawned = 0
            for c in farmers_r:
                if spawned < n_spawns * 2:
                    environment.assign_group(c, "spawn warrior")
                    spawned += 1
                else:
                    environment.assign_group(c, "farm")
        else:
            # All remaining farmers farm
            for c in farmers_r:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Check total damage from available attackers (sm < 4) to see if final push works
        available_attackers = [c for c in components if c.steps_since_meal < 4]
        total_damage = sum(3 if c.role == "Warrior" else 1 for c in available_attackers)

        # Final push: if available attackers can kill dragon this step, ALL attack
        # (only those with sm < 4 can attack anyway, so this is about including farmers)
        if total_damage >= dragon_hp:
            for c in available_attackers:
                environment.assign_group(c, "attack")
            for c in components:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
            return

        # Normal operation:
        for c in components:
            if c.steps_since_meal >= 4:
                # HARD CONSTRAINT: must go to village
                environment.assign_group(c, "village")
            else:
                # Can attack, do it
                environment.assign_group(c, "attack")
```