

Looking at the failures, the core issue is the "2 attacks before returning" constraint. When a warrior enters the cave with sm=2, they arrive at sm=3, and our return-at-sm≥4 rule gives them only 1 attack. 

**Fix**: Only send warriors to cave when their village sm ≤ 1. This guarantees:
- sm=0 in village → arrive cave sm=1 → attack at sm=1,2,3 → return at sm=4 (3 attacks)
- sm=1 in village → arrive cave sm=2 → attack at sm=2,3 → return at sm=4 (2 attacks)

For dragon kill: keep rotation tight, spawn aggressively, and in late-game (dragon < 30 HP), send everyone even if it means a 1-attack trip (still worth it because dragon regen = 5/step).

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

        # Count villagers needing food within 2 steps (in village or returning from cave)
        upcoming_meals = sum(1 for c in components if c.steps_since_meal >= 4)
        cave_comps = [w for w in all_warriors if w.location == "Cave"] + \
                     [f for f in all_farmers if f.location == "Cave"]
        upcoming_meals += sum(1 for c in cave_comps if c.steps_since_meal >= 3)
        meal_reserve = upcoming_meals + 3

        # P1: MUST EAT (sm >= 5)
        for c in components:
            if c.steps_since_meal >= 5:
                assignments[c] = "eat"

        # P2: EAT at sm == 4 (to avoid 1-HP starvation loss)
        for c in components:
            if c not in assignments and c.steps_since_meal >= 4 and wheat >= meal_reserve:
                assignments[c] = "eat"

        # P3: Spawn warrior aggressively
        remaining = [c for c in components if c not in assignments]
        if total_warriors < 7 and wheat >= 12 + meal_reserve and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn warrior"
                assignments[spawn_pool[1]] = "spawn warrior"
                remaining = [c for c in remaining if c not in assignments]

        # P4: Spawn farmer if production is weak
        remaining = [c for c in components if c not in assignments]
        if total_farmers < 3 and wheat >= 10 + meal_reserve and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn farmer"
                assignments[spawn_pool[1]] = "spawn farmer"
                remaining = [c for c in remaining if c not in assignments]

        # P5: Send warriors to cave - only when sm <= 1 so they get >=2 attacks
        # Special case: late game (dragon <= 25), send even with sm <= 3 (1 attack still worth it)
        remaining = [c for c in components if c not in assignments]
        send_threshold = 1
        if dragon_hp <= 25:
            send_threshold = 3  # desperation mode
        elif dragon_hp <= 50:
            send_threshold = 2

        warriors_to_send = sorted(
            [c for c in remaining if c.role == "Warrior" 
             and c.steps_since_meal <= send_threshold and c.hp >= 3],
            key=lambda x: x.steps_since_meal
        )
        for w in warriors_to_send:
            assignments[w] = "cave"

        # P6: Send farmers to cave only in extreme late-game desperation
        if dragon_hp <= 10:
            remaining = [c for c in components if c not in assignments]
            farmers_to_send = [c for c in remaining if c.role == "Farmer" 
                              and c.steps_since_meal == 0 and c.hp >= 3]
            for f in farmers_to_send[:1]:
                assignments[f] = "cave"

        # P7: Rest farm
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

            # Very low HP - retreat to survive (avoid dragon one-shot)
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # Must leave before starving: sm=4 in cave → village sm=5 → eat (no HP loss)
            # sm=5 in cave → village sm=6 → starvation begins. Too risky.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Attack
            environment.assign_group(c, "attack")
```