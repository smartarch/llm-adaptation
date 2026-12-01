

Looking at the failures, the core issues are:
1. **Dragon not killed** - not enough warriors attacking, not enough spawned
2. **Warriors staying in village too long** - too conservative about sending them to cave (sm ≤ 1 is very restrictive)
3. **Not spawning aggressively enough**

Key math: 100 HP dragon with 5 HP/step regen. Need sustained >5 damage/step. With 4 warriors attacking 3 times per 6-step cycle, we get ~2 avg attacks/step = 6 damage, net 1/step. Way too slow. Need 6+ warriors for meaningful progress.

Strategy fixes:
- Send warriors to cave at sm ≤ 3 (they get 1-3 attacks before returning)
- Return from cave at sm ≥ 5 (arrive village at sm=6, eat immediately, lose only 1 HP once)
- Spawn warriors VERY aggressively (lower threshold)
- Spawn farmers early for wheat economy
- Prioritize warrior rotation to maintain continuous dragon attacks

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

        assignments = {}

        # P1: MUST EAT (sm >= 5) - will starve if they don't eat now
        for c in components:
            if c.steps_since_meal >= 5:
                assignments[c] = "eat"

        # P2: EAT if sm == 4 and we have wheat available
        # Count how many villagers will need to eat in next step
        villagers_in_village = [c for c in components if c not in assignments]
        will_starve_next = sum(1 for c in villagers_in_village if c.steps_since_meal >= 4)
        
        # Check cave villagers that will return needing meals soon
        cave_comps = [w for w in all_warriors if w.location == "Cave"] + \
                     [f for f in all_farmers if f.location == "Cave"]
        cave_will_return_needy = sum(1 for c in cave_comps if c.steps_since_meal >= 3)
        
        wheat_needed_for_imminent = will_starve_next + cave_will_return_needy
        
        for c in components:
            if c not in assignments and c.steps_since_meal >= 4:
                if wheat >= 1:  # Always eat if we can afford it
                    assignments[c] = "eat"
                    wheat -= 1

        # P3: Spawn warrior aggressively - need warriors to kill dragon
        remaining = [c for c in components if c not in assignments]
        spawn_wheat_cost = 12
        # Keep reserve for meals: 1 per villager + 2 buffer
        meal_reserve = total_villagers + 2
        
        if total_warriors < 6 and wheat >= spawn_wheat_cost + meal_reserve and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn warrior"
                assignments[spawn_pool[1]] = "spawn warrior"
                remaining = [c for c in remaining if c not in assignments]

        # P4: Spawn farmer if very few farmers (need wheat production)
        remaining = [c for c in components if c not in assignments]
        if total_farmers < 3 and wheat >= 10 + meal_reserve and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn farmer"
                assignments[spawn_pool[1]] = "spawn farmer"
                remaining = [c for c in remaining if c not in assignments]

        # P5: Send warriors to cave - be aggressive!
        # sm <= 2: arrive at sm <= 3, get 1-2 attacks before returning
        remaining = [c for c in components if c not in assignments]
        warriors_to_send = sorted(
            [c for c in remaining if c.role == "Warrior" 
             and c.steps_since_meal <= 2 and c.hp >= 3],
            key=lambda x: x.steps_since_meal  # send freshest first
        )
        for w in warriors_to_send:
            assignments[w] = "cave"

        # P6: If dragon is almost dead, send ALL warriors regardless of sm
        if dragon_hp <= 20:
            remaining = [c for c in components if c not in assignments]
            all_warriors_remaining = [c for c in remaining if c.role == "Warrior" and c.hp >= 2]
            for w in all_warriors_remaining:
                if w.steps_since_meal <= 4:
                    assignments[w] = "cave"

        # P7: Everything else farms
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            # Dragon dead - go home
            if dragon_hp <= 0:
                environment.assign_group(c, "village")
                continue

            # Must leave: sm=5 → arrive village sm=6 → eat (lose 1 HP but survive)
            # sm=4 → arrive village sm=5 → eat (no HP loss)
            # We prefer sm >= 4 to avoid HP loss
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
                continue

            # If sm == 4, still stay and attack one more time, then leave next step
            # This gives more attacks but risks 1 HP loss
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Very low HP - retreat to survive
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # Otherwise attack
            environment.assign_group(c, "attack")
```