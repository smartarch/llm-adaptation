

To reduce turns from 25 to ideally ~18-20, I need more simultaneous attackers (5-6 warriors) to overcome Dragon's 5 HP/step regen faster. Key changes:

1. **Target 8 warriors** for 4-5 simultaneous attackers → 10-15 net dmg/step vs Dragon's 5 regen
2. **Spawn 2 pairs/step early** while food allows
3. **NEVER send farmers to cave** — each farmer there loses 5 wheat/step food production for only 1 dmg. All excess wheat should spawn warriors (3 dmg/12 wheat).
4. **Keep exactly 2 farmers farming** always (10 wheat/step easily feeds 10 villagers needing ~1.7 wheat/step)
5. **Return from cave at ssm≥4** (proven safe), giving 4 attack cycles per rotation → ~7-step cycle → need ~8 warriors for 4-5 continuous attackers
6. **First warriors attack by step 2** (send to cave step 1)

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

        # Must eat if ssm >= 4 (next step travel → ssm=5, eat → ssm=6, safe)
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # Priority 1: Feed hungry villagers
        wheat_left = wheat
        for c in must_eat:
            if wheat_left > 0:
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                # No wheat: farm to produce (risky but only option)
                environment.assign_group(c, "farm")

        if not ok:
            return

        # Reserve for upcoming meals (cave villagers with ssm >= 2 will need food soon)
        upcoming = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal >= 2:
                upcoming += 1
        for f in environment.farmers:
            if f.location == "Cave" and f.steps_since_meal >= 2:
                upcoming += 1
        reserve = upcoming + 2
        surplus = max(0, wheat_left - reserve)

        warriors_ok = [c for c in ok if c.role == "Warrior"]
        farmers_ok = [c for c in ok if c.role == "Farmer"]
        total_warriors = len(environment.warriors)

        # Priority 2: Spawn warriors — aggressively, up to 2 pairs/step early
        target_warriors = 8
        max_pairs = 2 if step <= 14 else 1
        spawned_ids = set()
        pairs_done = 0

        while (surplus >= 12
               and total_warriors + pairs_done * 2 < target_warriors
               and pairs_done < max_pairs):
            # Build pool: farmers beyond 2 (keep 2 for food), then any warriors
            pool = list(farmers_ok)
            pool += list(warriors_ok)
            # Filter out already-spawned
            pool = [c for c in pool if id(c) not in spawned_ids]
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

        # Priority 3: Keep 2 farmers farming for food production
        num_farm = min(len(farmers_ok), 2)
        # If very low food, farm more temporarily
        if wheat_left < 3 and len(farmers_ok) >= 3:
            num_farm = 3
        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[num_farm:]

        # Priority 4: ALL warriors go to cave immediately (maximize attack timing)
        for w in warriors_ok:
            environment.assign_group(w, "cave")

        # Priority 5: Surplus farmers → farm (NOT cave; ROI is better for food/warriors)
        for f in surplus_farmers:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Return to village when ssm >= 4 (travel→5, eat→6, safe)
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_attack = [c for c in components if c.steps_since_meal < 4]

        for c in must_return:
            environment.assign_group(c, "village")

        if not can_attack:
            return

        # ALL who can attack SHOULD attack (maximize DPS vs regen)
        for c in can_attack:
            environment.assign_group(c, "attack")
```