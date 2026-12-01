

Looking at the failures, I see two issues:

1. **Eating constraint**: At `s_s_m >= 4` in cave, my code had an exception for `dragon_hp <= 6` that allowed them to stay and attack. This must never happen. The fix: always go to village at `s_s_m >= 4`, no exceptions.

2. **0% win rate**: The strategy wasn't aggressive enough in getting warriors deployed. Warriors need to cycle: 3 attacks → 1 move back → 1 eat → 1 move forward = 3 damage per 6 steps per warrior. With 5-6 warriors staggered, I get ~3 simultaneous attackers = 9 damage/step, no regen, 100 HP killed in ~12 steps of full rotation + building phase.

Key changes:
- Remove all dragon_hp overrides on eating constraints (starving villagers deal 0 damage anyway)
- Send warriors to cave more aggressively starting step 2
- Spawn warriors aggressively with proper wheat checks
- Simpler, more reliable rotation logic

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Separate eaters (s_s_m >= 4 must eat NOW)
        eaters = []
        non_eaters = []
        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
                environment.assign_group(c, "eat")
            else:
                non_eaters.append(c)

        if not non_eaters:
            return

        # If dragon is very low HP, everyone rushes to cave (but only if safe to eat later)
        if dragon_hp <= 8:
            for c in non_eaters:
                if c.steps_since_meal <= 1:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "eat")
            return

        # Spawn warriors aggressively in early-mid game
        spawned = set()
        remaining = list(non_eaters)

        # Only spawn when we have enough attackers in cave (so we don't lose coverage)
        can_spawn_w = (step <= 12 and total_warriors < 8 and wheat >= 12
                       and (warriors_in_cave >= 2 or step <= 2))
        if can_spawn_w:
            # Pick 2 villagers to spawn with (prefer warriors since they farm less)
            pool = [c for c in remaining if id(c) not in spawned]
            war_pool = [c for c in pool if c.role == "Warrior"]
            far_pool = [c for c in pool if c.role == "Farmer"]
            spawn_pool = war_pool + far_pool

            if len(spawn_pool) >= 2:
                c1 = spawn_pool[0]
                c2 = spawn_pool[1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                spawned.add(id(c1))
                spawned.add(id(c2))
                wheat -= 12

        # Also spawn a farmer early for wheat economy if we're low on farmers
        remaining = [c for c in non_eaters if id(c) not in spawned]
        if step <= 3 and total_farmers < 3 and wheat >= 10:
            farm_fodder = [c for c in remaining if c.role == "Warrior"]
            if len(farm_fodder) >= 2:
                environment.assign_group(farm_fodder[0], "spawn farmer")
                environment.assign_group(farm_fodder[1], "spawn farmer")
                spawned.add(id(farm_fodder[0]))
                spawned.add(id(farm_fodder[1]))

        remaining = [c for c in non_eaters if id(c) not in spawned]
        if not remaining:
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # How many warriors to send to cave
        # Target: maintain 3-4 warriors in cave for good DPS
        # Each warrior can stay 3 steps (attack at s_s_m 0,1,2; go village at 3 or 4)
        if step <= 2:
            target_cave = min(2, total_warriors)
        elif step <= 5:
            target_cave = min(3, total_warriors)
        elif step <= 10:
            target_cave = min(4, total_warriors)
        elif step <= 20:
            target_cave = min(4, total_warriors)
        else:
            target_cave = total_warriors  # desperate, send all

        need_new = max(0, target_cave - warriors_in_cave)
        need_new = min(need_new, len(warriors_rem))

        # Only send warriors with low s_s_m to cave (they need s_s_m <= 2 to be useful)
        # Arrive at cave with s_s_m + 1, need at least 2 steps of useful time
        cave_ready = [w for w in warriors_rem if w.steps_since_meal <= 2]
        other_warriors = [w for w in warriors_rem if w.steps_since_meal > 2]

        sent = 0
        for w in cave_ready:
            if sent < need_new:
                environment.assign_group(w, "cave")
                sent += 1
            else:
                environment.assign_group(w, "farm")

        for w in other_warriors:
            # High s_s_m warriors should eat or farm
            if w.steps_since_meal >= 3:
                environment.assign_group(w, "eat")
            else:
                environment.assign_group(w, "farm")

        for f in farmers_rem:
            if step >= 25 and dragon_hp <= 25 and f.steps_since_meal <= 1:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # s_s_m >= 4: MUST go to village. No exceptions!
            # Arrive village with s_s_m=5, eat next step. Safe.
            # s_s_m < 4: attack the dragon
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```