

The regression came from tightening the cave-return threshold (ssm≥3) which caused too-frequent rotations and attack gaps, plus over-spawning to 8 warriors which strained food. I'll revert to the proven 100%-win structure (ssm≥4 return, everyone attacks, 2 farmers minimum) but add one improvement: target **7 warriors** with up to 2 spawn-pairs early when food permits, and send surplus farmers to the cave earlier as backup attackers for extra DPS. This increases sustained damage while keeping the safe rotation rhythm that prevented starvation and gaps.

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
        total_pop = len(environment.warriors) + len(environment.farmers)

        # Must eat if ssm >= 4 (travel + eat = 2 more steps, max = 6)
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # Priority 1: feed hungry villagers
        wheat_left = wheat
        for c in must_eat:
            if wheat_left > 0:
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                # No food available — farm to produce wheat urgently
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
        reserve = upcoming + 2
        surplus = max(0, wheat_left - reserve)

        warriors_ok = [c for c in ok if c.role == "Warrior"]
        farmers_ok = [c for c in ok if c.role == "Farmer"]
        total_warriors = len(environment.warriors)

        # Priority 2: Spawn warriors aggressively (target 7 warriors)
        # Up to 2 pairs per step in early game, 1 pair later
        target_warriors = 7
        max_pairs_per_step = 2 if step <= 12 else 1
        spawned_ids = set()
        pairs_this_step = 0

        while (surplus >= 12
               and total_warriors + len(spawned_ids) // 2 < target_warriors
               and pairs_this_step < max_pairs_per_step):
            # Build spawn pool: prefer excess farmers (beyond 2 needed for food),
            # then any warriors not yet heading to cave
            pool = [c for c in farmers_ok if id(c) not in spawned_ids]
            # Keep 2 farmers for food production when possible
            if len(pool) > 2:
                pool = pool[2:]
            pool += [c for c in warriors_ok if id(c) not in spawned_ids]
            # If desperate (no warriors yet), can use all farmers
            if not pool and step <= 4:
                pool = [c for c in farmers_ok if id(c) not in spawned_ids]
            if len(pool) < 2:
                break
            a, b = pool[0], pool[1]
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            spawned_ids.add(id(a))
            spawned_ids.add(id(b))
            surplus -= 12
            pairs_this_step += 1

        warriors_ok = [c for c in warriors_ok if id(c) not in spawned_ids]
        farmers_ok = [c for c in farmers_ok if id(c) not in spawned_ids]

        if not (warriors_ok or farmers_ok):
            return

        # Priority 3: Farm to produce wheat (2-3 farmers)
        num_farm = min(len(farmers_ok), 2)
        if wheat_left < 4 and len(farmers_ok) >= 3:
            num_farm = 3
        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[num_farm:]

        # Priority 4: Send warriors to cave (ALL warriors go)
        for w in warriors_ok:
            environment.assign_group(w, "cave")

        # Priority 5: Surplus farmers to cave for backup DPS once core established
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        for f in surplus_farmers:
            if warriors_in_cave >= 2 or step >= 12:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Leave cave when ssm >= 4 (travel→5, eat→6) — safe, allows 3-4 attack steps
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_stay = [c for c in components if c.steps_since_meal < 4]

        # Return hungry villagers to village
        for c in must_return:
            environment.assign_group(c, "village")

        if not can_stay:
            return

        # ALL villagers who stay attack — maximize DPS to overcome regen
        for c in can_stay:
            environment.assign_group(c, "attack")
```