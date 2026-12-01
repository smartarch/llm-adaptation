

Looking at the failures, I need to fix:

1. **Dragon never dies**: Need continuous attack coverage. Warriors must be staggered by 2-3 steps so at least 1 always attacks (preventing dragon regen of +5 HP/step).
2. **Warriors dying with no replacement**: Need aggressive spawning, especially when `total_warriors == 0`.
3. **Spawning when `< 5` villagers**: Must use pairs of farmers for spawning even when only 2 farmers exist.

**Strategy**: 
- **Cave**: `sc≥4` → MUST leave (hard rule). `sc≤3` → attack.
- **Village warriors**: `sc≥4` → eat. `sc 1-3` → eat (reset to 0 for optimal cycle). `sc=0` → send to cave (**max 1/step** for staggering).
- **Village farmers**: `sc≥4` → eat. `sc=3` → eat. `sc≤2` → farm or spawn warrior.
- **Spawning**: Aggressively spawn when `total_warriors < 5` or `cave_warriors == 0`, using pairs of farmers when wheat ≥ 12 + total_villagers. When `total_villagers < 5`, allow all farmers to spawn.

Each warrior gets exactly **3 attack steps** (sc=1,2,3 after arriving at sc=1) per 6-step cycle. **2 warriors staggered by 3 steps** gives continuous coverage. **3 warriors staggered by 2 steps** gives even better coverage with overlap.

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
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers
        cave_warriors = sum(1 for w in environment.warriors if w.location == "Cave")

        # Categorize by role and steps_since_meal
        must_eat = []
        warriors_sc0 = []
        warriors_sc123 = []
        farmers_ok = []
        farmers_sc3 = []

        for c in components:
            sc = c.steps_since_meal
            if sc >= 4:
                must_eat.append(c)
            elif c.role == "Warrior":
                if sc == 0:
                    warriors_sc0.append(c)
                else:
                    warriors_sc123.append(c)
            else:
                if sc <= 2:
                    farmers_ok.append(c)
                else:
                    farmers_sc3.append(c)

        # Priority 1: sc >= 4 MUST eat
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Priority 2: Warriors at sc 1-3 eat to reset to sc=0
        # This ensures they go to cave at sc=0, arriving at sc=1,
        # giving exactly 3 attack steps (sc=1,2,3) before sc=4 departure
        for c in warriors_sc123:
            environment.assign_group(c, "eat")

        # Priority 3: Warriors at sc=0 → cave (1 per step for stagger)
        for i, c in enumerate(warriors_sc0):
            if i == 0:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Priority 4: Farmers at sc=3 eat
        for c in farmers_sc3:
            environment.assign_group(c, "eat")

        # Priority 5: Farmers at sc 0-2 → farm or spawn warrior
        spawn_list = []
        farm_pool = list(farmers_ok)

        need_warriors = (total_warriors < 5) or (cave_warriors == 0)
        reserve = total_villagers
        can_afford = wheat >= 12 + reserve

        if need_warriors and can_afford and len(farm_pool) >= 2:
            # When few villagers, can sacrifice farming for spawning
            min_farm = 0 if total_villagers < 5 else 2
            surplus = max(0, len(farm_pool) - min_farm)
            num_pairs = surplus // 2
            affordable = max(0, int((wheat - reserve) // 12))
            num_pairs = min(num_pairs, affordable)

            for _ in range(num_pairs):
                spawn_list.append(farm_pool.pop(0))
                spawn_list.append(farm_pool.pop(0))

        for c in farm_pool:
            environment.assign_group(c, "farm")
        for c in spawn_list:
            environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # HARD RULE: sc >= 4 must go village NOW
        # (travel = 1 step, arrive at sc=5, eat at sc=5 < 6 → safe)
        # sc >= 5 would be TOO LATE (arrive village at sc=6 = starving)
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```