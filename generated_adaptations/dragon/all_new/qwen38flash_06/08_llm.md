

Looking at the failures, the main issues are:
1. Dragon not killed in time → need more warriors attacking continuously
2. Farmers should NEVER go to cave (optional constraint violated)
3. Warriors not going to cave enough / returning too quickly
4. Not spawning villagers aggressively enough when < 5 total

Key strategy changes:
- Farmers NEVER go to cave - they farm, eat, and spawn
- Warriors go to cave when sm ≤ 3 (arrive with sm ≤ 4, get 2+ attacks)
- Warriors leave cave at sm ≥ 5 (they get sm=5 in cave, travel, arrive village at sm=6→eat)
- Actually be safer: leave at sm ≥ 4
- Spawn aggressively: total < 6 villagers AND wheat ≥ cost + reserve
- More aggressive sending of warriors in later steps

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

        # Reserve wheat: 1 meal per villager + buffer
        reserve = total_villagers + 2

        assignments = {}

        # P1: CRITICAL EAT - must eat NOW or will starve
        for c in components:
            if c.steps_since_meal >= 5:
                assignments[c] = "eat"

        # P2: Spawn aggressively when few villagers and wheat allows
        # Test hint: "when fewer than 5 villagers, enough wheat and free farmers, spawn"
        remaining = [c for c in components if c not in assignments]
        
        if total_villagers < 6 and dragon_hp > 0:
            # Try to spawn a warrior first (more damage)
            if wheat >= 12 + reserve:
                spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 3]
                if len(spawn_pool) >= 2:
                    assignments[spawn_pool[0]] = "spawn warrior"
                    assignments[spawn_pool[1]] = "spawn warrior"
                    remaining = [c for c in remaining if c not in assignments]
            # If can't spawn warrior but can spawn farmer and need farmers
            elif wheat >= 10 + reserve and total_farmers <= 2:
                spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 3]
                if len(spawn_pool) >= 2:
                    assignments[spawn_pool[0]] = "spawn farmer"
                    assignments[spawn_pool[1]] = "spawn farmer"
                    remaining = [c for c in remaining if c not in assignments]

        # Additional spawn: even if >= 6 villagers, spawn warriors if lots of wheat
        remaining = [c for c in components if c not in assignments]
        if total_warriors < 4 and wheat >= 12 + reserve and dragon_hp > 0:
            spawn_pool = [c for c in remaining if c.steps_since_meal <= 3 and c.hp >= 3]
            if len(spawn_pool) >= 2:
                assignments[spawn_pool[0]] = "spawn warrior"
                assignments[spawn_pool[1]] = "spawn warrior"

        # P3: Eat if sm >= 4 (safe margin before starvation)
        for c in components:
            if c not in assignments and c.steps_since_meal >= 4:
                assignments[c] = "eat"

        # P4: Send WARRIORS to cave (never send farmers!)
        remaining = [c for c in components if c not in assignments]
        warriors_to_send = [
            c for c in remaining
            if c.role == "Warrior" and c.steps_since_meal <= 3 and c.hp >= 2
        ]
        # Prioritize fresher warriors
        warriors_to_send.sort(key=lambda x: x.steps_since_meal)
        for c in warriors_to_send:
            assignments[c] = "cave"

        # P5: Everything else farms
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            # Dragon is dead - go home
            if dragon_hp <= 0:
                environment.assign_group(c, "village")
                continue

            # MUST leave to eat before starving (sm=5, travel→village at sm=6, eat)
            # At sm=5 in cave: assign village (travel), next step village at sm=6, eat
            # At sm=6 would starve 1 step. So leave at sm>=5 is risky.
            # Leave at sm>=4: arrive village at sm=5, eat. Safe.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue

            # Very low HP - retreat (avoid 40% dragon counter / 20% eat)
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue

            # Otherwise attack the Dragon
            environment.assign_group(c, "attack")
```