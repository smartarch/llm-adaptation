

Looking at the test failures and low win rate, the issues are:

1. **Dragon regens 5 HP/step when unattacked** - I need continuous attack coverage with zero gaps
2. **Warriors not deployed aggressively enough** - they should go to cave even with s_s_m up to 2 (still getting 1-2 attacks)
3. **Spawn logic needs to be simpler and more reliable**
4. **Endgame needs more aggressive rush**

The math: Each warrior attacks 3 times per 6-step cycle = 1.5 DPS. Need 4+ simultaneous attackers for net positive DPS. With 6 warriors staggered: ~3 attackers = 9 DPS - 5 regen = 4 net = ~25 steps. Need to build fast and never have attack gaps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Track wheat budget for eating and spawning
        wb = wheat

        # --- Absolute rule: s_s_m >= 4 must eat NOW or they starve next step ---
        # (They've been going 5 steps without food already; step 6 = starve)
        # But we can only eat if we have wheat. If no wheat, assign farm (can't eat without wheat)
        urgent = [c for c in components if c.steps_since_meal >= 4]
        for c in urgent:
            if wb >= 1:
                environment.assign_group(c, "eat")
                wb -= 1
            else:
                environment.assign_group(c, "farm")

        # Remaining components (s_s_m <= 3)
        rest = [c for c in components if c.steps_since_meal <= 3]
        if not rest:
            return

        # --- Endgame: everyone rushes if dragon nearly dead ---
        if dragon_hp <= 10:
            for c in rest:
                if c.steps_since_meal <= 1:
                    environment.assign_group(c, "cave")
                elif wb >= 1:
                    environment.assign_group(c, "eat")
                    wb -= 1
                else:
                    environment.assign_group(c, "farm")
            return

        # --- Pre-filter by role for spawn decisions ---
        # We want: some warriors go to cave, some spawn, rest farm.
        # Farmers farm to produce wheat. Some may eat if hungry.

        # --- Spawn warriors when beneficial ---
        # Conditions: have 2 idle villagers, wheat >= 12, need more warriors, not too late
        spawn_fodder_ids = set()
        war_pool = [c for c in rest if c.role == "Warrior" and c.steps_since_meal <= 1]
        far_pool = [c for c in rest if c.role == "Farmer" and c.steps_since_meal <= 1]
        # Use warriors as spawn fodder first (they farm less)
        spawn_candidates = war_pool + far_pool

        if (wb >= 12 and len(spawn_candidates) >= 2
                and total_warriors < 7 and step <= 12):
            # Don't spawn if we'd lose too many attackers from cave
            if warriors_in_cave >= 2 or total_warriors <= 2 or step <= 3:
                environment.assign_group(spawn_candidates[0], "spawn warrior")
                environment.assign_group(spawn_candidates[1], "spawn warrior")
                wb -= 12
                spawn_fodder_ids = {id(spawn_candidates[0]), id(spawn_candidates[1])}

        # Rebuild pools excluding spawn fodder
        warriors_avail = [c for c in rest if c.role == "Warrior"
                          and id(c) not in spawn_fodder_ids]
        farmers_avail = [c for c in rest if c.role == "Farmer"
                         and id(c) not in spawn_fodder_ids]

        # --- Warriors: decide cave vs farm vs eat ---
        # Target: maintain 3-4 attackers in cave at all times
        if total_warriors <= 2:
            target_cave = 2
        elif total_warriors <= 4:
            target_cave = 3
        elif total_warriors <= 6:
            target_cave = 3
        else:
            target_cave = 4

        # Be more aggressive if dragon HP is getting concerning
        if dragon_hp <= 50 and step >= 8:
            target_cave = max(target_cave, 4)
        if step >= 22:
            target_cave = total_warriors  # all warriors rush

        need_from_village = max(0, target_cave - warriors_in_cave)

        for w in warriors_avail:
            if w.steps_since_meal >= 3:
                # Too hungry to make a good trip; eat if possible, else farm
                if wb >= 1:
                    environment.assign_group(w, "eat")
                    wb -= 1
                else:
                    environment.assign_group(w, "farm")
            elif need_from_village > 0 and w.steps_since_meal <= 2:
                environment.assign_group(w, "cave")
                need_from_village -= 1
            else:
                # Not needed in cave right now; if getting hungry, eat
                if w.steps_since_meal == 2 and wb >= 1:
                    environment.assign_group(w, "eat")
                    wb -= 1
                else:
                    environment.assign_group(w, "farm")

        # --- Farmers: farm to produce wheat ---
        for f in farmers_avail:
            if f.steps_since_meal >= 3:
                if wb >= 1:
                    environment.assign_group(f, "eat")
                    wb -= 1
                else:
                    environment.assign_group(f, "farm")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for c in components:
            # s_s_m >= 4: MUST go to village now
            # If they stay, next step s_s_m=5, then 6 = starving. No exception.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # Attack the dragon! Every second without attack = 5 HP regen.
                environment.assign_group(c, "attack")
```