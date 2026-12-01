

# Improved Strategy Analysis

After analyzing the game mechanics, I identified several key optimizations:

1. **Dragon healing prevention**: Dragon heals 5 HP/step only when NOBODY attacks. With 3 staggered warriors (each attacking 2 of 6 steps), we get continuous DPS of 3 with zero healing. With 6 warriors (3 groups of 2), we get DPS of 6, killing in ~17 attack steps.

2. **Stagger via step-based grouping**: Instead of sending all warriors at once (causing synchronized eating cycles), I assign warriors to groups based on their position in the warrior list, using `step % 3` to stagger cave deployments by 2 steps.

3. **Farmers stay farming**: A farmer farming produces 5 wheat/step, which funds more warriors (3 DPS each). A farmer in cave only does 1 damage. Keep farmers productive.

4. **Aggressive early spawning**: Spawn warrior pairs ASAP to reach 6 warriors quickly.

5. **Emergency farmer DPS**: Only when dragon HP is critical and there are gaps in coverage.

6. **Minimize village idle time**: Warriors go to cave immediately after eating cycle allows; no extra farming steps.

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        dragon_attacked = dragon_hp < 100  # first attack has happened

        # --- Categorize components ---
        must_eat = []
        available_warriors = []
        available_farmers = []

        for c in components:
            if c.steps_since_meal >= 4:
                must_eat.append(c)
            elif c.role == "Warrior":
                available_warriors.append(c)
            else:
                available_farmers.append(c)

        # --- Priority 1: Eat (mandatory survival) ---
        for c in must_eat:
            environment.assign_group(c, "eat")

        # --- Priority 2: Spawn warriors aggressively early ---
        # We want to build up to 6 warriors ASAP for continuous DPS of 6
        total_warriors = sum(1 for w in environment.warriors)
        total_farmers = sum(1 for f in environment.farmers)
        spawn_pool = list(available_farmers) + list(available_warriors)

        # Number of spawns we can do this step (pairs available, wheat)
        # Reserve wheat for eating: each villager needs 1 wheat every 6 steps
        total_villagers = total_warriors + total_farmers
        eating_reserve = max(6, total_villagers)  # safe margin
        available_wheat = wheat - eating_reserve

        num_spawns = 0
        spawn_budget = 12
        while len(spawn_pool) >= 2 and available_wheat >= spawn_budget and total_warriors < 8:
            environment.assign_group(spawn_pool[0], "spawn warrior")
            environment.assign_group(spawn_pool[1], "spawn warrior")
            available_wheat -= spawn_budget
            spawn_pool = spawn_pool[2:]
            total_warriors += 1
            num_spawns += 1

        # Update available lists after spawning
        spawned_set = set(id(c) for c in spawn_pool)
        available_farmers = [c for c in available_farmers if id(c) not in spawned_set]
        available_warriors = [c for c in available_warriors if id(c) not in spawned_set]

        # --- Priority 3: Send warriors to cave with staggering ---
        # Use step % 3 to create 3 waves for continuous coverage
        # Warriors are divided into 3 groups by their index in the warriors list
        all_warriors = environment.warriors
        warrior_index_map = {}
        for i, w in enumerate(all_warriors):
            warrior_index_map[id(w)] = i

        wave = step % 3

        # Count warriors currently in cave
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # In early game (dragon HP still high, we have few warriors), send all
        # In mid/late game, stagger using wave system
        if total_warriors <= 4 or not dragon_attacked:
            # Send ALL available warriors to cave immediately
            for c in available_warriors:
                environment.assign_group(c, "cave")
            available_warriors = []
        else:
            # Stagger: send warriors whose group index matches current wave
            sent = []
            for c in available_warriors:
                idx = warrior_index_map.get(id(c), 0)
                if idx % 3 == wave:
                    sent.append(c)
                elif warriors_in_cave < 3:
                    # If too few in cave, send extra regardless of wave
                    sent.append(c)
                elif dragon_hp <= 20:
                    # Emergency: send all
                    sent.append(c)

            sent_set = set(id(c) for c in sent)
            for c in sent:
                environment.assign_group(c, "cave")
            available_warriors = [c for c in available_warriors if id(c) not in sent_set]

        # --- Priority 4: Emergency - send surplus farmers if dragon nearly dead ---
        emergency_farmers = []
        if dragon_hp <= 8 and len(available_farmers) > 3:
            emergency_farmers = available_farmers[3:]
            available_farmers = available_farmers[:3]
        elif dragon_hp <= 4 and len(available_farmers) > 1:
            emergency_farmers = available_farmers[1:]
            available_farmers = available_farmers[:1]

        for c in emergency_farmers:
            environment.assign_group(c, "cave")

        # --- Priority 5: Remaining warriors (not sent) - farm or stay ---
        for c in available_warriors:
            environment.assign_group(c, "farm")

        # --- Priority 6: Farmers farm for wheat ---
        for c in available_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        # --- Priority 1: Return to village if eating is urgent ---
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")

        # --- Priority 2: Everyone else attacks the dragon ---
        for c in components:
            if c.steps_since_meal < 4:
                environment.assign_group(c, "attack")
```