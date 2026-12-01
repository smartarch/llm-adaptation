

## Strategy Description

The adaptation strategy focuses on three key objectives:
1. **Kill the Dragon ASAP** by sending warriors to the cave and maintaining continuous attacks
2. **Prevent starvation** by ensuring every villager eats at least once every 6 steps (using a conservative threshold of 4 steps in the cave, since they need 1 step to travel + 1 step to eat)
3. **Sustain the economy** by keeping enough farmers to produce wheat for food and warrior spawning

**Village Logic (priority order):**
- Villagers with `steps_since_meal >= 4` MUST eat immediately
- Healthy warriors with low `steps_since_meal` are dispatched to the cave
- When wheat is sufficient (≥15) and total warriors < 5, spawn new warriors using pairs of villagers
- All remaining villagers farm to produce wheat

**Cave Logic:**
- Warriors with `steps_since_meal >= 4` must return to village (they'll arrive, eat, and return in time to avoid starvation)
- Low-HP villagers (≤1) retreat to avoid death from dragon's counter-attacks
- Everyone else attacks the Dragon every step (preventing 5 HP regen)

This gives each warrior a ~3-attack-per-7-step rotation. With multiple warrior groups, attacks stay near-continuous, dealing ~9+ net damage per step (net of 5 regen), killing the Dragon in ~15 steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_farmers = environment.farmers
        all_warriors = environment.warriors

        cave_warriors = [c for c in all_warriors if c.location == "Cave"]
        cave_farmers = [c for c in all_farmers if c.location == "Cave"]
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)

        # Calculate how many effective attackers are in cave
        cave_damage = sum(
            3 if c.role == "Warrior" else 1
            for c in cave_warriors + cave_farmers
            if c.steps_since_meal < 6 and c.hp > 0
        )

        # Estimate wheat needed: food for all + buffer
        total_villagers = total_farmers + total_warriors
        wheat_for_food = total_villagers + 3

        assignments = {}

        # Priority 1: CRITICAL EAT - steps_since_meal >= 4
        for c in components:
            if c.steps_since_meal >= 4:
                assignments[c] = "eat"

        # Priority 2: Eat if sm >= 3 and wheat is plentiful
        if wheat >= wheat_for_food + 10:
            for c in components:
                if c not in assignments and c.steps_since_meal >= 3:
                    assignments[c] = "eat"

        # Priority 3: Send healthy warriors to cave (only if safe to rotate)
        remaining = [c for c in components if c not in assignments]
        for c in remaining:
            if (c.role == "Warrior" and
                    c.steps_since_meal <= 2 and
                    c.hp >= 3 and
                    dragon_hp > 0):
                assignments[c] = "cave"

        # Priority 4: Spawn warriors when wheat is available and warriors < 5
        remaining = [c for c in components if c not in assignments]
        spawn_candidates = [
            c for c in remaining
            if c.steps_since_meal <= 2 and c.hp >= 2
        ]

        # Only spawn if we can afford wheat AND still feed everyone
        if (len(spawn_candidates) >= 2 and
                total_warriors < 5 and
                wheat >= 12 + wheat_for_food):
            num_pairs = min(1, len(spawn_candidates) // 2)
            if num_pairs >= 1:
                for i in range(num_pairs * 2):
                    assignments[spawn_candidates[i]] = "spawn warrior"

        # Priority 5: Spawn farmer if critically few farmers
        remaining = [c for c in components if c not in assignments]
        spawn_candidates = [
            c for c in remaining
            if c.steps_since_meal <= 2 and c.hp >= 2
        ]
        if (total_farmers <= 1 and
                len(spawn_candidates) >= 2 and
                wheat >= 10 + wheat_for_food):
            assignments[spawn_candidates[0]] = "spawn farmer"
            assignments[spawn_candidates[1]] = "spawn farmer"

        # Priority 6: Eat if sm >= 3 (moderate urgency)
        for c in components:
            if c not in assignments and c.steps_since_meal >= 3:
                assignments[c] = "eat"

        # Priority 7: Everything else farms
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        for c in components:
            # MUST leave to eat - will travel(1) + eat(1), arrives before starvation
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Too weak to survive dragon's counter-attack
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # If no wheat produced and need food soon, return
            if wheat == 0 and c.steps_since_meal >= 2:
                environment.assign_group(c, "village")
                continue

            # Otherwise, attack the Dragon every step to prevent regen
            environment.assign_group(c, "attack")
```