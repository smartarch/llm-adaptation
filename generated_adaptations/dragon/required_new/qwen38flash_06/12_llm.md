

Looking at the failures, the main issues are:
1. **`no_initial_warriors`**: Without initial warriors, we need to spawn warriors faster and send them to the cave sooner
2. **`seed=3`**: Dragon counterattacks kill warriors, reducing DPS; need more aggressive warrior replacement

Key changes:
- **Spawn warriors continuously** (not limited to step 20), even at cost of some farming
- **Send ALL warriors to cave immediately** — no holding back to farm
- **In cave: everyone attacks** to maximize DPS and prevent regen
- **More aggressive food management**: trust farming output to sustain; only reserve for imminent meals
- **Lower target to 5-6 warriors** but keep spawning replacements as warriors die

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

        # Categorize by hunger (must eat if ssm >= 4, accounting for 1 travel step)
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # Priority 1: Feed hungry villagers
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

        # Priority 2: Count upcoming meals needed (cave villagers who will need food soon)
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

        # Priority 3: Spawn warriors aggressively
        # Keep spawning as long as we can afford it and need more warriors
        target_warriors = 6
        spawned_ids = set()

        while (surplus >= 12
               and len(warriors_ok) + len(farmers_ok) - len(spawned_ids) >= 2
               and total_warriors + len(spawned_ids) // 2 < target_warriors):
            # Build spawn pool: use warriors first (they farm less), then excess farmers
            pool = [c for c in warriors_ok if id(c) not in spawned_ids]
            pool += [c for c in farmers_ok if id(c) not in spawned_ids]

            if len(pool) < 2:
                break

            a, b = pool[0], pool[1]
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            spawned_ids.add(id(a))
            spawned_ids.add(id(b))
            surplus -= 12

        # Remove spawned from working pools
        warriors_ok = [c for c in warriors_ok if id(c) not in spawned_ids]
        farmers_ok = [c for c in farmers_ok if id(c) not in spawned_ids]

        if not (warriors_ok or farmers_ok):
            return

        # Priority 4: Farm to produce wheat
        # Keep 2 farmers minimum for food production
        num_farm = min(len(farmers_ok), 2)
        # If food is very tight, farm more
        if wheat_left < 4 and len(farmers_ok) >= 3:
            num_farm = 3

        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[num_farm:]

        # Priority 5: Send warriors to cave (ALL warriors go, no holding back)
        for w in warriors_ok:
            environment.assign_group(w, "cave")

        # Priority 6: Send surplus farmers to cave once warriors are established
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        for f in surplus_farmers:
            if warriors_in_cave >= 2 or step >= 15:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Leave cave when hungry enough: ssm >= 4 means (ssm+1=5 travel, ssm+2=6 eat) — safe
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_stay = [c for c in components if c.steps_since_meal < 4]

        # Return hungry villagers to village for food
        for c in must_return:
            environment.assign_group(c, "village")

        if not can_stay:
            return

        # ALL remaining villagers attack — maximize DPS to prevent regen
        for c in can_stay:
            environment.assign_group(c, "attack")
```