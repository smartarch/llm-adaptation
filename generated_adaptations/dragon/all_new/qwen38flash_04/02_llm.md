

## Strategy Description

My adaptation strategy focuses on:

1. **Survival first**: Never let any villager starve. Villagers in the cave with `steps_since_meal >= 4` are sent back to the village (1 travel step → arrive at 5 → eat next step). Villagers in the village with `steps_since_meal >= 4` are forced to eat immediately.

2. **Aggressive early-game buildup**: In early steps, assign pairs of farmers to "spawn warrior" to quickly build attack force. Warriors are immediately sent to the cave to prevent dragon HP regeneration.

3. **Sustained assault with rotation**: Warriors attack the dragon continuously. They rotate back for meals every ~6 steps (going to village, eating, returning). I try to keep at least some warriors always attacking to prevent the 5 HP/step regen.

4. **Wheat economy**: Keep the minimum necessary farmers producing wheat (roughly `total_villagers / 5` farmers at 5 wheat/step to cover the 1 wheat/villager/6-steps eating cost plus spawn costs).

5. **Endgame all-in**: Once dragon HP drops below 50, send all available (non-starving) villagers to the cave to attack. No more spawning.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.farmers) + len(environment.warriors)

        # Step 1: Force eat for anyone about to starve
        must_eat = [v for v in components if v.steps_since_meal >= 4]
        remaining = [v for v in components if v.steps_since_meal < 4]
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat_after_eat = wheat - len(must_eat)

        # Separate remaining into farmers and warriors
        farmers = [v for v in remaining if v.role == "Farmer"]
        warriors = [v for v in remaining if v.role == "Warrior"]

        # Determine how many farmers we need for wheat sustainability
        # Each villager needs 1 wheat / 6 steps → total/6 wheat/step
        # A farmer produces 5 wheat/step → need at least ceil(total/30) + 1 farmers
        min_farmers = max(1, min(len(farmers), (total_villagers + 29) // 30 + 1))

        # Decide spawn vs farm vs cave for farmers
        spawn_count = 0  # how many farmers we dedicate to spawning
        farm_count = min_farmers

        # Early game spawning: if enough wheat and we have extra farmers
        if step < 20 and wheat_after_eat >= 26 and dragon_hp > 40:
            # Can afford a warrior spawn (12) plus some buffer for farming
            if len(farmers) > farm_count + 2:
                spawn_count = 2  # 2 farmers in spawn warrior group
                farm_count = min(farm_count, len(farmers) - spawn_count)
            elif len(farmers) == farm_count + 2 and wheat_after_eat >= 14:
                spawn_count = 2
                farm_count = max(1, len(farmers) - spawn_count)

        # Endgame: send extra farmers to attack
        send_farmers_to_cave = 0
        if dragon_hp <= 50 and len(farmers) > min_farmers:
            send_farmers_to_cave = len(farmers) - min_farmers

        # Assign farmers
        idx = 0
        for i in range(spawn_count):
            environment.assign_group(farmers[idx], "spawn warrior")
            idx += 1
        for i in range(farm_count):
            if idx < len(farmers):
                environment.assign_group(farmers[idx], "farm")
                idx += 1
        # Remaining farmers go to cave if endgame, otherwise farm
        while idx < len(farmers):
            if idx - farm_count - spawn_count < send_farmers_to_cave:
                environment.assign_group(farmers[idx], "cave")
            else:
                environment.assign_group(farmers[idx], "farm")
            idx += 1

        # Assign warriors: always send to cave to attack
        for v in warriors:
            environment.assign_group(v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Must go eat soon to avoid starvation
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            # Too damaged, retreat to village to recover (HP is precious)
            elif v.hp <= 2 and dragon_hp > 20:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```