

Looking at the failures, the core problem is **not enough sustained damage** on the Dragon. Warriors rotate out of the cave (travel + eat = 2 steps lost) creating gaps where the Dragon regens 5 HP. I need:

1. **More aggressive spawning**: Build 6+ warriors quickly
2. **Staggered cave entry**: Send warriors to cave ~1-2 per step so rotations overlap
3. **In cave: everyone attacks** (no "stay in cave" group) to maximize DPS
4. **Late-game aggression**: After step 10, send surplus farmers to cave for extra damage
5. **Better food accounting**: Track meals needed precisely without over-reserving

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

        # Categorize by hunger
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # 1) Feed hungry villagers (highest priority)
        wheat_after_eat = wheat
        for c in must_eat:
            if wheat_after_eat > 0:
                environment.assign_group(c, "eat")
                wheat_after_eat -= 1
            else:
                environment.assign_group(c, "farm")

        if not ok:
            return

        # 2) Count villagers who will need to eat soon (cave villagers with high ssm)
        upcoming_meals = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal >= 3:
                upcoming_meals += 1
        for f in environment.farmers:
            if f.location == "Cave" and f.steps_since_meal >= 3:
                upcoming_meals += 1

        reserve = upcoming_meals + 1
        surplus = max(0, wheat_after_eat - reserve)

        warriors_ok = [c for c in ok if c.role == "Warrior"]
        farmers_ok = [c for c in ok if c.role == "Farmer"]
        total_warriors = len(environment.warriors)

        # 3) Spawn warriors aggressively (up to 2 pairs per step, target 7 warriors)
        target_warriors = 7
        spawned_set = set()

        if (len(ok) >= 2 and total_warriors < target_warriors
                and surplus >= 12 and step <= 20):
            # Build spawn pool: prefer warriors, then excess farmers (keep 2 for farming)
            pool = list(warriors_ok)
            extra_farmers = farmers_ok[2:]
            pool.extend(extra_farmers)

            # Also add first 2 farmers if desperate (no warriors, no food producers issue)
            if len(pool) < 2 and len(farmers_ok) >= 2:
                pool = list(farmers_ok)

            max_pairs = min(2, len(pool) // 2)
            # Don't spawn more than needed
            pairs_needed = max(0, target_warriors - total_warriors) // 2 + 1
            max_pairs = min(max_pairs, pairs_needed)

            pairs_done = 0
            for i in range(max_pairs):
                a, b = pool[2 * i], pool[2 * i + 1]
                environment.assign_group(a, "spawn warrior")
                environment.assign_group(b, "spawn warrior")
                spawned_set.add(id(a))
                spawned_set.add(id(b))
                surplus -= 12
                pairs_done += 1

            warriors_ok = [c for c in warriors_ok if id(c) not in spawned_set]
            farmers_ok = [c for c in farmers_ok if id(c) not in spawned_set]

        if not (warriors_ok or farmers_ok):
            return

        # 4) Farming: keep 2 farmers for food production
        num_farm = min(len(farmers_ok), 2)
        # In late game or food crisis, can farm more
        if surplus < 2 and len(farmers_ok) >= 3:
            num_farm = 3

        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[num_farm:]

        # 5) Warriors: ALL go to cave (stagger via arrival timing naturally)
        for w in warriors_ok:
            environment.assign_group(w, "cave")

        # 6) Surplus farmers: send to cave if warriors are established, else farm
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        for f in surplus_farmers:
            if warriors_in_cave >= 2 or step >= 12:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Villagers who must return to eat: ssm >= 4 means travel(ssm→5) then eat
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_attack = [c for c in components if c.steps_since_meal < 4]

        for c in must_return:
            environment.assign_group(c, "village")

        if not can_attack:
            return

        # ALL villagers who can stay attack the Dragon (maximize DPS)
        # Warriors deal 3, Farmers deal 1 - both contribute
        for c in can_attack:
            environment.assign_group(c, "attack")
```