

Looking at the current performance (100% win rate, 24 turns), I'll optimize for fewer turns by:

1. **Spawning more warriors** (cap 7→9) with lower thresholds, since warrior rotation is the main damage bottleneck
2. **Spawning farmers more readily** (cap 3→4) to sustain wheat production for aggressive warrior spawning
3. **Tightening warrior dispatch**: send warriors at sm≤1 (arrive cave sm≤2) to maximize attack time per cycle; in mid-game, also send sm=2 warriors for extra pressure
4. **Late-game desperation**: send farmers to cave when dragon HP is low (1 dmg/warrior still beats 5 regen if combined)
5. **Smarter wheat reservation**: reserve for imminent meals only (not for all villagers), freeing wheat for earlier spawns
6. **Avoid sending warriors with very low HP** to cave to reduce death rate (dead warrior = 0 damage vs 3)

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
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)
        total_villagers = total_warriors + total_farmers

        # Reserve wheat only for villagers who will imminently need food (sm >= 4 in village
        # or sm >= 3 in cave, meaning they'll return soon needing a meal)
        imminent = 0
        for c in components:
            if c.steps_since_meal >= 4:
                imminent += 1
        for w in all_warriors:
            if w.location == "Cave" and w.steps_since_meal >= 3:
                imminent += 1
        for f in all_farmers:
            if f.location == "Cave" and f.steps_since_meal >= 3:
                imminent += 1
        meal_reserve = imminent + 2

        assignments = {}

        # P1: MUST EAT (sm >= 5) — avoid starvation HP loss
        for c in components:
            if c.steps_since_meal >= 5:
                assignments[c] = "eat"

        # P2: Eat at sm == 4 if we can comfortably afford it
        for c in components:
            if c not in assignments and c.steps_since_meal >= 4 and wheat >= meal_reserve:
                assignments[c] = "eat"

        remaining = [c for c in components if c not in assignments]

        # P3: Spawn warriors aggressively — more warriors = faster kill
        # Higher cap (9) and lower threshold; just need to cover spawn cost + imminent meals
        if total_warriors < 9 and dragon_hp > 0 and wheat >= 12 + meal_reserve:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                # Prefer pairs of farmers (warriors are more valuable in rotation)
                farmers_in_pool = [c for c in spawn_pool if c.role == "Farmer"]
                if len(farmers_in_pool) >= 2:
                    a, b = farmers_in_pool[0], farmers_in_pool[1]
                else:
                    a, b = spawn_pool[0], spawn_pool[1]
                assignments[a] = "spawn warrior"
                assignments[b] = "spawn warrior"
                remaining = [c for c in remaining if c not in assignments]

        # P4: Spawn farmers to keep wheat flowing if production is low
        remaining = [c for c in components if c not in assignments]
        # Estimate farm output if all current village farmers farm:
        village_farmers_farming = sum(1 for c in remaining if c.role == "Farmer")
        if total_farmers < 5 and village_farmers_farming <= 3 and wheat >= 10 + meal_reserve and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn farmer"
                assignments[spawn_pool[1]] = "spawn farmer"
                remaining = [c for c in remaining if c not in assignments]

        # P5: Send warriors to cave
        # Send at sm <= 1 normally (arrive sm <= 2, get 2-3 attacks before return at sm=4)
        # Mid-game (dragon < 60): also send sm=2 (arrive sm=3, 1-2 attacks, more total pressure)
        # Late-game desperation (dragon <= 25): send anyone sm <= 3 with HP >= 2
        if dragon_hp <= 25:
            send_threshold = 3
            min_hp = 2
        elif dragon_hp <= 60:
            send_threshold = 2
            min_hp = 3
        else:
            send_threshold = 1
            min_hp = 3

        remaining = [c for c in components if c not in assignments]
        warriors_to_send = sorted(
            [c for c in remaining if c.role == "Warrior"
             and c.steps_since_meal <= send_threshold and c.hp >= min_hp],
            key=lambda x: x.steps_since_meal
        )
        for w in warriors_to_send:
            assignments[w] = "cave"

        # P6: In extreme late game, send fed farmers to cave for +1 dmg each
        if dragon_hp <= 15:
            remaining = [c for c in components if c not in assignments]
            fed_farmers = [c for c in remaining if c.role == "Farmer"
                           and c.steps_since_meal <= 1 and c.hp >= 3]
            for f in fed_farmers[:2]:
                assignments[f] = "cave"

        # P7: Everyone else farms
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            if dragon_hp <= 0:
                environment.assign_group(c, "village")
                continue

            # Retreat before starvation: sm=4 in cave -> village sm=5 -> eat (no HP loss)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Very low HP - retreat so dragon counter doesn't kill us
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            environment.assign_group(c, "attack")
```