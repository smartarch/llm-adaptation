

The failing test shows that my spawn logic is too aggressive with wheat spending, leaving 0 wheat for villagers who will need to eat next step. I need to properly reserve wheat for ALL villagers who will need meals soon (including those in the Cave who are about to cycle back). I'll also optimize for faster kills by being more decisive.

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
        all_villagers = environment.warriors + environment.farmers
        n_total = len(all_villagers)

        # Sort by hunger priority (most urgent first)
        remaining = sorted(components, key=lambda c: -c.steps_since_meal)
        assigned = set()

        # === PRIORITY 1: EAT (s_m >= 3 to give safety margin) ===
        for c in remaining:
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                wheat -= 1

        remaining = [c for c in remaining if id(c) not in assigned]
        if not remaining:
            return

        # === PRIORITY 2: SPAWN (with proper wheat reservation) ===
        # Reserve wheat for villagers who will need meals in next ~2 steps.
        # Count ALL villagers (village + cave) with s_m >= 2.
        # Cave villagers with s_m=3-4 will cycle back and need to eat soon.
        # Village villagers with s_m=3+ may not have eaten yet this step.
        meals_due = 0
        for v in all_villagers:
            if v.steps_since_meal >= 2:
                meals_due += 1
        # Also subtract what we already spent on eating this step
        meals_due = max(0, meals_due - (n_total - len(remaining)))
        reserve = meals_due
        spare = max(0, wheat - reserve)

        spawned = set()
        w_rem_before_spawn = [c for c in remaining if c.role == "Warrior"]
        f_rem_before_spawn = [c for c in remaining if c.role == "Farmer"]
        n_warriors = len(environment.warriors)

        # Spawn warriors aggressively to build attack force
        if spare >= 12 and len(remaining) >= 2 and n_warriors < 8:
            pool = f_rem_before_spawn + w_rem_before_spawn
            for c in pool[:2]:
                environment.assign_group(c, "spawn warrior")
                spawned.add(id(c))
                spare -= 12

        # If population < 5, also try to spawn a farmer for economy
        if n_total < 5 and spare >= 10:
            pool2 = [c for c in remaining if id(c) not in spawned]
            if len(pool2) >= 2:
                for c in pool2[:2]:
                    environment.assign_group(c, "spawn farmer")
                    spawned.add(id(c))
                    spare -= 10

        remaining = [c for c in remaining if id(c) not in spawned]
        if not remaining:
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # === PRIORITY 3: SEND WARRIORS TO CAVE ===
        # Always send warriors at s_m <= 2 to build attack coverage fast
        # Even 1 attacker prevents the 5 HP regen
        for c in warriors_rem:
            if dragon_hp > 0 and c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # === PRIORITY 4: FARMERS ===
        # Send farmers to cave when dragon is low (finish blow with 1 dmg each)
        for c in farmers_rem:
            if dragon_hp > 0 and dragon_hp <= 3 and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                # Must return now: arrives village at s_m=5, eats at s_m=5
                # Staying would mean s_m=6 = starve
                environment.assign_group(c, "village")
            elif dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```