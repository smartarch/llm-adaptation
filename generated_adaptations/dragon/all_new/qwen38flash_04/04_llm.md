

Looking at the failures, the main issues are:
1. Dragon isn't being killed (0% win rate) - not enough attack pressure
2. Not spawning warriors aggressively enough when wheat allows
3. Warriors not attacking enough before leaving cave
4. Not having enough warriors attacking continuously (dragon regens 5HP/step)

Key fix strategy:
- **Aggressive early spawning**: Whenever wheat ≥ spawn_cost + meal_reserve, spawn warriors immediately
- **Continuous attack**: Always try to have warriors in cave attacking; if none in cave, spawn one ASAP
- **Safe meal rotation**: Warriors in cave leave at s_s_m ≥ 4 (arrive village at 5, eat immediately - never starve)
- **Keep farming minimum**: At least 1 farmer always farms for wheat income
- **Endgame push**: When dragon ≤ 20 HP, send extra farmers to cave too

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_villagers = environment.warriors + environment.farmers
        total = len(all_villagers)
        warriors_in_cave = sum(1 for v in environment.warriors if v.location == "Cave")
        farmers_in_cave = sum(1 for v in environment.farmers if v.location == "Cave")

        # Separate components by urgency and type
        must_eat = []
        farmers = []
        warriors = []
        for v in components:
            if v.steps_since_meal >= 4:
                must_eat.append(v)
            elif v.role == "Farmer":
                farmers.append(v)
            else:
                warriors.append(v)

        # Priority 1: Must eat
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat -= len(must_eat)

        # Priority 2: Spawning logic
        # Warrior spawn costs 12, Farmer spawn costs 10
        # Reserve enough wheat for upcoming meals (each villager needs 1/step every 6 steps)
        # Keep at least 2 free farmers available for spawning

        spawned_w = 0
        spawned_f = 0

        if len(farmers) >= 2:
            # Spawn warrior if: few villagers, no/few warriors in cave, or just need attack power
            need_warrior = (warriors_in_cave == 0) or (warriors_in_cave < 2 and step < 22) or (total < 5)
            if need_warrior and wheat >= 12 + total:
                environment.assign_group(farmers[0], "spawn warrior")
                environment.assign_group(farmers[1], "spawn warrior")
                spawned_w = 2
                farmers = farmers[2:]
                wheat -= 12

        if len(farmers) >= 2 and spawned_w == 0:
            # Spawn warrior if still need more attack power and have enough wheat
            need_warrior = (warriors_in_cave == 0) or (total < 5)
            if need_warrior and wheat >= 12 + total:
                environment.assign_group(farmers[0], "spawn warrior")
                environment.assign_group(farmers[1], "spawn warrior")
                spawned_w = 2
                farmers = farmers[2:]
                wheat -= 12

        # Spawn a farmer if very few villagers and we have enough extra wheat
        if len(farmers) >= 2 and total < 5 and wheat >= 10 + total:
            environment.assign_group(farmers[0], "spawn farmer")
            environment.assign_group(farmers[1], "spawn farmer")
            spawned_f = 2
            farmers = farmers[2:]
            wheat -= 10

        # Priority 3: Remaining farmers - at least 1 farms, extras go to cave in endgame
        if farmers:
            # Keep at least 1 farmer farming
            environment.assign_group(farmers[0], "farm")
            for f in farmers[1:]:
                if dragon_hp <= 25 and len(farmers) > 2:
                    environment.assign_group(f, "cave")
                else:
                    environment.assign_group(f, "farm")

        # Priority 4: Warriors in village - send to cave to attack
        for w in warriors:
            environment.assign_group(w, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Must go to village to eat before starving
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 2 and dragon_hp > 30:
                # Very damaged warriors retreat to survive (unless endgame)
                environment.assign_group(v, "village")
            else:
                # Attack the dragon
                environment.assign_group(v, "attack")
```