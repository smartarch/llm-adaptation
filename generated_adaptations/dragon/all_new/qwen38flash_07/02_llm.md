

Looking at this problem, I need to design a strategy that:
1. **Quickly builds warriors** for maximum damage output (3 dmg each vs farmer's 1)
2. **Maintains continuous attacks** to prevent dragon regeneration (5 HP/step when unattacked)
3. **Manages eating rotation** to prevent starvation (must eat every 6 steps, food only in Village)
4. **Sustains wheat production** for eating and spawning

Key insight: With eating/travel cycles (~5-6 steps per rotation), we need to stagger multiple warriors to ensure at least one attacks every step. The strategy prioritizes warriors for damage and farmers for economy, with farmers joining the attack when safe.

Eating safety: In cave, leave when `steps_since_meal >= 3` (travel + arrive + eat stays under 6). In village, eat when `steps_since_meal >= 3`. Only send to cave when `steps_since_meal <= 1` to allow safe attack window.

```python
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Categorize: must eat NOW (hungry or just traveled back)
        eaters = [c for c in components if c.steps_since_meal >= 3]
        remaining = [c for c in components if c.steps_since_meal < 3]

        for c in eaters:
            environment.assign_group(c, "eat")

        # Spawning priority (early game: build warriors)
        spawn_assigned = []
        if step <= 6 and len(remaining) >= 2:
            if wheat >= 12:
                to_spawn = remaining[:2]
                spawn_assigned = to_spawn
                for c in to_spawn:
                    environment.assign_group(c, "spawn warrior")
            elif wheat >= 10 and step <= 3:
                to_spawn = remaining[:2]
                spawn_assigned = to_spawn
                for c in to_spawn:
                    environment.assign_group(c, "spawn farmer")
        elif step <= 10 and len(remaining) >= 2 and wheat >= 14:
            to_spawn = remaining[:2]
            spawn_assigned = to_spawn
            for c in to_spawn:
                environment.assign_group(c, "spawn warrior")

        remaining = [c for c in remaining if c not in spawn_assigned]

        warriors_village = [c for c in remaining if c.role == "Warrior"]
        farmers_village = [c for c in remaining if c.role == "Farmer"]

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # Send warriors to cave to attack (only if they can sustain it)
        for c in warriors_village:
            if c.steps_since_meal <= 1 and c.hp >= 3:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "eat")

        # Farmers: prioritize farming, send extras to cave for damage
        # Estimate wheat needed: ~1 per villager per 6 steps + spawning costs
        total_villagers = len([v for v in environment.warriors] + [v for v in environment.farmers])
        needed_farming_output = max(3, total_villagers // 3)  # rough sustainability
        min_farmers_farming = max(1, min(needed_farming_output, len(farmers_village)))

        if wheat < 12:
            min_farmers_farming = len(farmers_village)

        # In endgame (dragon nearly dead), send extra farmers to cave
        send_farmers_to_cave = dragon_hp <= 20 and len(farmers_in_cave) < 2

        for i, c in enumerate(farmers_village):
            if i < min_farmers_farming:
                environment.assign_group(c, "farm")
            elif send_farmers_to_cave and c.hp >= 3 and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            elif step >= 5 and warriors_in_cave < 2 and c.hp >= 3 and c.steps_since_meal <= 1:
                # Need more attackers
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Must retreat to eat
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
            # Very low HP: retreat to survive
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Farmers with low HP in cave: retreat
            elif c.role == "Farmer" and c.hp <= 2:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```