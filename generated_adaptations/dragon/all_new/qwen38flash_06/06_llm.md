

Looking at the test failures, I need to address several issues:
1. Dragon not killed in time → need more aggressive warrior deployment and spawning
2. Warriors not spawning when wheat >= 16 and villagers < 5 → need less restrictive spawn conditions
3. Warriors not attacking 2+ times before returning → tighten cave departure conditions
4. Need to spawn farmers too for wheat production

Key strategy changes:
- Spawn aggressively when total villagers < 6 and wheat covers cost + reserve
- Send warriors to cave when `steps_since_meal <= 2` (they arrive with sm 3-4, still get 1-2 attacks, but we prioritize dragon damage)
- Warriors stay in cave until `sm >= 4` (arrive village at sm=5, eat)
- Spawn both warriors AND farmers
- Keep farm priority to sustain wheat production

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)

        # Reserve: one meal per villager + buffer
        wheat_reserve = total_villagers + 3

        assignments = {}

        # P1: CRITICAL EAT - sm >= 5 means they will starve next step
        for c in components:
            if c.steps_since_meal >= 5:
                assignments[c] = "eat"

        # P2: Send warriors to cave (sm <= 2 to allow at least some attacks)
        # Prioritize sm=0 warriors first
        warriors_sorted = sorted(
            [c for c in components if c.role == "Warrior" and c not in assignments and c.steps_since_meal <= 2 and c.hp >= 2],
            key=lambda x: x.steps_since_meal
        )
        for c in warriors_sorted:
            if c.hp >= 2:
                assignments[c] = "cave"

        # P3: Also send healthy farmers to cave if we have enough warriors
        # Only if we have 3+ warriors to maintain attack pressure
        if total_warriors >= 3:
            farmers_for_cave = sorted(
                [c for c in components if c.role == "Farmer" and c not in assignments 
                 and c.steps_since_meal <= 1 and c.hp >= 3],
                key=lambda x: x.steps_since_meal
            )
            for c in farmers_for_cave[:1]:  # Send at most 1 farmer to cave
                assignments[c] = "cave"

        # P4: Eat if sm >= 4 (safety margin before starvation)
        for c in components:
            if c not in assignments and c.steps_since_meal >= 4:
                assignments[c] = "eat"

        # P5: Spawn warriors aggressively
        remaining = [c for c in components if c not in assignments]
        # Condition: fewer than 6 warriors AND enough wheat for spawn cost + reserve
        if (total_warriors < 6 and 
                wheat >= 12 + wheat_reserve and
                dragon_hp > 0):
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 2]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn warrior"
                assignments[spawn_pool[1]] = "spawn warrior"

        # P6: Spawn farmers if we need more wheat production
        remaining = [c for c in components if c not in assignments]
        if (total_farmers < 4 and 
                wheat >= 10 + wheat_reserve and
                dragon_hp > 0):
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 2]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn farmer"
                assignments[spawn_pool[1]] = "spawn farmer"

        # P7: Spawn any villager when very few total villagers and lots of wheat
        remaining = [c for c in components if c not in assignments]
        if (total_villagers < 5 and 
                wheat >= 12 + total_villagers):
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 2]
            if len(spawn_pool) >= 2:
                # Prefer warrior spawn for damage, fall back to farmer
                if total_warriors < total_farmers and wheat >= 12 + wheat_reserve:
                    assignments[spawn_pool[0]] = "spawn warrior"
                    assignments[spawn_pool[1]] = "spawn warrior"
                elif wheat >= 10 + wheat_reserve:
                    assignments[spawn_pool[0]] = "spawn farmer"
                    assignments[spawn_pool[1]] = "spawn farmer"

        # P8: Everything else farms
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            # MUST return to eat - arrives village at sm+1, needs to eat before sm=6
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Too low HP - retreat to avoid death
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # Dragon is dead - no point staying
            if dragon_hp <= 0:
                environment.assign_group(c, "village")
                continue

            # Otherwise attack - do NOT return early to ensure 2+ attacks per visit
            environment.assign_group(c, "attack")
```