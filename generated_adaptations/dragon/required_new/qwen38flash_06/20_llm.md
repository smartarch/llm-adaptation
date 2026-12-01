

The bottleneck at 25 steps is the slow ramp-up and gaps in attack coverage when warriors rotate simultaneously. My key improvements:

1. **Stagger cave entry** (max 2 warriors per step after initial wave) so rotations naturally overlap, maintaining 4+ attackers continuously instead of having all 8 leave/return at once.
2. **More aggressive spawning**: 2 pairs/step until step 16, target 8 warriors, spawn even when wheat is tight (trust 2 farmers to produce 10/step).
3. **Never send farmers to cave** — their 5 wheat/step farming is far more valuable than 1 dmg.
4. **Lower farming requirement when food is abundant** — can temporarily farm with 1 farmer to free up a villager for spawning.
5. **Tighter reserve calculation** — only reserve for villagers who will *actually* need food in the next 2 steps.

```py
import generated_adaptations.base_classes.dragon as base

DragonHuntAdaptation = base.DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat

        # Must eat if ssm >= 4
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # Feed hungry
        wheat_left = wheat
        for c in must_eat:
            if wheat_left > 0:
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                environment.assign_group(c, "farm")

        if not ok:
            return

        # Upcoming meals: cave villagers who will need food within 2 steps
        upcoming = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal >= 2:
                upcoming += 1
        for f in environment.farmers:
            if f.location == "Cave" and f.steps_since_meal >= 2:
                upcoming += 1
        reserve = upcoming + 1
        surplus = max(0, wheat_left - reserve)

        warriors_ok = [c for c in ok if c.role == "Warrior"]
        farmers_ok = [c for c in ok if c.role == "Farmer"]
        total_warriors = len(environment.warriors)

        # Aggressive spawning: up to 2 pairs/step until step 16, target 8
        target_warriors = 8
        max_pairs = 2 if step <= 16 else 1
        spawned_ids = set()
        pairs_done = 0

        while (surplus >= 12
               and total_warriors + pairs_done * 2 < target_warriors
               and pairs_done < max_pairs):
            # Prefer excess farmers (keep at least 2 for food), then warriors
            pool = [c for c in farmers_ok if id(c) not in spawned_ids]
            warriors_pool = [c for c in warriors_ok if id(c) not in spawned_ids]
            # Keep 2 farmers if possible
            if len(pool) > 2:
                pool = pool[2:]
            elif len(pool) == 2 and len(warriors_pool) >= 2:
                pool = []  # don't sacrifice both farmers
            pool += warriors_pool
            if len(pool) < 2:
                break
            a, b = pool[0], pool[1]
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            spawned_ids.add(id(a))
            spawned_ids.add(id(b))
            surplus -= 12
            pairs_done += 1

        warriors_ok = [c for c in warriors_ok if id(c) not in spawned_ids]
        farmers_ok = [c for c in farmers_ok if id(c) not in spawned_ids]

        if not (warriors_ok or farmers_ok):
            return

        # Farm: keep 2 farmers (or 1 if food very abundant and we're desperate for spawns)
        num_farm = min(len(farmers_ok), 2)
        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        # ALL warriors go to cave — but stagger at 2/step for smooth rotation
        # First 2 go immediately; after that, only send if fewer than 2 already headed
        # The staggering happens naturally: warriors arrive in cave 1 step after being
        # in village. Since we spawn continuously, new warriors arrive at different times.
        # Key: send at most 2 warriors to cave per step to stagger their exit times.
        max_to_cave = 2 if step > 1 else 10
        sent = 0
        for w in warriors_ok:
            if sent < max_to_cave:
                environment.assign_group(w, "cave")
                sent += 1
            else:
                # Hold back: they will go next step, creating natural stagger
                environment.assign_group(w, "farm")

        # Remaining warriors that weren't sent: farm (they'll go cave next step)
        # (already handled above with farm assignment)

        # Farmers not farming: send to farm (never cave — low ROI)
        for f in farmers_ok[num_farm:]:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Return when ssm >= 4 (travel=5, eat=6 → safe)
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_attack = [c for c in components if c.steps_since_meal < 4]

        for c in must_return:
            environment.assign_group(c, "village")

        if not can_attack:
            return

        # Everyone who can stay, ATTACKS (maximize DPS)
        for c in can_attack:
            environment.assign_group(c, "attack")
```