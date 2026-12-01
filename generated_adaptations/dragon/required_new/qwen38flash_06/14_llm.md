

To reduce turns from 24.7, I analyzed the bottleneck: Dragon regen (5 HP/step) requires **4+ warriors attacking simultaneously** to get net +7 dmg/step. My strategy should:
1. Get warriors to cave immediately (step 1)
2. Spawn warriors aggressively from farmer pairs (farmers produce enough food)
3. Maintain 4+ attackers via staggered rotation (6 warriors cycling 4-at-a-time)
4. Don't waste rotation slots on farmers (only 1 dmg, big food opportunity cost)
5. Keep minimal farming (2 farmers = 10 wheat/step) — enough to sustain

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

        # Must eat if ssm >= 4 (travel + eat = 2 more steps, max = 6)
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # Priority 1: feed hungry
        wheat_left = wheat
        for c in must_eat:
            if wheat_left > 0:
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                environment.assign_group(c, "farm")

        if not ok:
            return

        # Reserve wheat for cave villagers who will need to eat soon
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

        # Priority 2: Spawn warriors aggressively (target 6-8 warriors)
        target_warriors = 8
        spawned_ids = set()

        # Spawn pool: use excess farmers (beyond 2 needed for food) and any warrior
        # We have ~2 farmers farming producing 10 wheat/step. Others can spawn.
        while (surplus >= 12 and total_warriors + len(spawned_ids) // 2 < target_warriors):
            pool = []
            # Prefer farmers beyond 2 farming (they produce wheat we don't need)
            pool += [c for c in farmers_ok if id(c) not in spawned_ids]
            # Then warriors not in cave (rare)
            pool += [c for c in warriors_ok if id(c) not in spawned_ids]
            if len(pool) < 2:
                break
            a, b = pool[0], pool[1]
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            spawned_ids.add(id(a))
            spawned_ids.add(id(b))
            surplus -= 12

        warriors_ok = [c for c in warriors_ok if id(c) not in spawned_ids]
        farmers_ok = [c for c in farmers_ok if id(c) not in spawned_ids]

        if not (warriors_ok or farmers_ok):
            return

        # Priority 3: Keep 2 farmers farming for food production
        num_farm = min(len(farmers_ok), 2)
        if wheat_left < 3 and len(farmers_ok) >= 3:
            num_farm = 3
        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[num_farm:]

        # Priority 4: ALL warriors go to cave immediately
        for w in warriors_ok:
            environment.assign_group(w, "cave")

        # Priority 5: Surplus farmers go to cave as extra damage (only late game)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        for f in surplus_farmers:
            if step >= 10 and warriors_in_cave >= 3:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Return when ssm >= 3 (1 travel step + 1 eat = 6 total, safe)
        must_return = [c for c in components if c.steps_since_meal >= 3]
        can_stay = [c for c in components if c.steps_since_meal < 3]

        for c in must_return:
            environment.assign_group(c, "village")

        if not can_stay:
            return

        # Everyone who stays attacks — maximize DPS to prevent regen
        for c in can_stay:
            environment.assign_group(c, "attack")
```