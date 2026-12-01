

# Adaptation Strategy for Dragon Hunt

## Strategy Overview

My strategy focuses on these key principles:

1. **Continuous Attack Pressure**: The Dragon regenerates 5 HP/step when not attacked. We must attack every single step after the first hit to avoid regen. This means always having attackers in the Cave.

2. **Warriors are Priority Attackers**: Warriors deal 3 damage vs 1 for farmers. Prioritize warriors for the Cave while keeping enough farmers to sustain the wheat economy.

3. **Food Management**: Villagers in the Cave cannot eat. With 1-step travel time, send villagers back when `steps_since_meal >= 4` (they arrive with 5, eat immediately). In the Village, assign eaters first when `steps_since_meal >= 5`.

4. **Cave Rotation Pipeline**: Never let all attackers die simultaneously. Rotate villagers: some attack, some travel back to eat, some prepare to go in. This ensures no gap in attacks.

5. **Early Spawning**: In early steps (0-5), spawn warriors using excess villagers + wheat to build a stronger attack force. Stop spawning after step ~8 when it's better to focus all villagers on attacking.

6. **HP Conservation**: Send villagers back to Village when HP is critically low (≤2), since they'll die to the Dragon's next splash.

7. **Farmers farm when needed**: Keep minimum farmers in the Village producing wheat to sustain the food cycle for everyone.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
import abc


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        eaters = []
        eaters_soon = []
        warriors_healthy = []
        warriors_weak = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 5:
                eaters.append(c)
            elif c.steps_since_meal >= 4:
                eaters_soon.append(c)
            elif c.role == "Warrior" and c.hp >= 3:
                warriors_healthy.append(c)
            elif c.role == "Warrior":
                warriors_weak.append(c)
            else:
                farmers.append(c)

        # Priority 1: Must eat NOW (will starve otherwise)
        for c in eaters:
            environment.assign_group(c, "eat")

        # Priority 2: Should eat soon (eat if wheat available)
        wheat = environment.farm.wheat
        for c in eaters_soon:
            if wheat >= len(eaters) + len(eaters_soon) + 1:
                environment.assign_group(c, "eat")
            elif c.role == "Warrior" and c.hp >= 4:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Priority 3: Spawn warriors early to build attack force
        spawn_done = False
        available_spawn = warriors_healthy + farmers
        if step <= 6 and len(available_spawn) >= 4 and wheat >= 20:
            # Use 2 villagers to spawn a warrior
            spawn_pair = available_spawn[:2]
            remaining = available_spawn[2:]
            for c in spawn_pair:
                environment.assign_group(c, "spawn warrior")
            spawn_done = True
            # Reassign remaining warriors and farmers
            for c in remaining:
                if c.role == "Warrior" and c.hp >= 3:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
        else:
            # Priority 3: Send healthy warriors to cave for attack
            for c in warriors_healthy:
                environment.assign_group(c, "cave")
            # Priority 4: Farmers stay and produce wheat
            for c in farmers:
                environment.assign_group(c, "farm")
            # Priority 5: Weak warriors farm
            for c in warriors_weak:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Must go back to eat before starving
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP - retreat to avoid death
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise, attack the Dragon to prevent regen and deal damage
            else:
                environment.assign_group(c, "attack")
```