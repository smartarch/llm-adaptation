

Looking at the failures:

1. **Invalid "eat" assignment when wheat=0**: Must check wheat > 0 before assigning to "eat"
2. **Unassigned components**: Need to ensure every component gets exactly one assignment
3. **Dragon not killed**: Need more aggressive warrior production and sustained attack rotation

Key improvements:
- Aggressively spawn warriors early (target 6 warriors in cave)
- Stagger cave entry to maintain continuous attacks
- Strict hunger threshold (leave cave at steps_since_meal >= 4)
- Handle wheat=0 edge case by farming instead of eating
- Ensure every component is assigned exactly once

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

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        warriors_in_village = sum(1 for w in environment.warriors if w.location == "Village")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_pop = total_warriors + total_farmers

        # Categorize by hunger (threshold 4: travel(1) + eat(1) = 2 steps, total = 6 max)
        hungry = [c for c in components if c.steps_since_meal >= 4]
        not_hungry = [c for c in components if c.steps_since_meal < 4]

        # 1) Hungry: eat if wheat available, else farm to produce
        for c in hungry:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                environment.assign_group(c, "farm")

        if not not_hungry:
            return

        # 2) Spawn warriors aggressively to build attack force
        target_total_warriors = 6
        farmers_nh = [c for c in not_hungry if c.role == "Farmer"]
        warriors_nh = [c for c in not_hungry if c.role == "Warrior"]

        # Minimum farmers needed for food production
        min_farmers_farming = 2
        max_spawns = 2  # max pairs per step

        if (wheat >= 12 and len(not_hungry) >= 2 and
                total_warriors < target_total_warriors and step < 22):
            # Pick spawn sources: prefer warriors (produce less wheat), then excess farmers
            spawn_pool = list(warriors_nh)
            if len(spawn_pool) < 2:
                # Add farmers beyond minimum needed for farming
                available_farmers = farmers_nh[min_farmers_farming:]
                spawn_pool += available_farmers
            # Also can use hungry-excess farmers if we have plenty
            if len(spawn_pool) < 2:
                spawn_pool += farmers_nh[:min_farmers_farming]

            actual_spawns = min(max_spawns, len(spawn_pool) // 2,
                                (target_total_warriors - total_warriors + 1) // 2)
            spawned = 0
            spawned_set = set()
            for i in range(actual_spawns):
                if (i + 1) * 2 > len(spawn_pool):
                    break
                a = spawn_pool[2 * i]
                b = spawn_pool[2 * i + 1]
                environment.assign_group(a, "spawn warrior")
                environment.assign_group(b, "spawn warrior")
                spawned_set.add(id(a))
                spawned_set.add(id(b))
                wheat -= 12
                spawned += 2

            # Remove spawned from working pools
            if spawned > 0:
                warriors_nh = [c for c in warriors_nh if id(c) not in spawned_set]
                farmers_nh = [c for c in farmers_nh if id(c) not in spawned_set]
                not_hungry = [c for c in not_hungry if id(c) not in spawned_set]

        # 3) Farm: keep at least 2 farmers farming, more if food is scarce
        food_shortage = wheat < (total_pop + 4)  # rough food estimate
        num_farm = len(farmers_nh)
        if not food_shortage:
            num_farm = min(len(farmers_nh), max(min_farmers_farming, 3 - warriors_in_cave))
        # If very early and no warriors yet, farm more
        if total_warriors == 0 and step < 5:
            num_farm = len(farmers_nh)

        farmers_farming = farmers_nh[:num_farm]
        farmers_surplus = farmers_nh[num_farm:]

        for f in farmers_farming:
            environment.assign_group(f, "farm")

        # 4) Send warriors to cave (priority)
        # Stagger: send at most 2 warriors to cave per step to avoid simultaneous departure
        max_warriors_to_cave = 2
        warriors_sent = 0
        for w in warriors_nh:
            if warriors_sent < max_warriors_to_cave or step < 4:
                environment.assign_group(w, "cave")
                warriors_sent += 1
            else:
                environment.assign_group(w, "farm")  # hold back, produce

        # 5) Surplus farmers: send to cave if enough warriors attacking, else farm
        for f in farmers_surplus:
            if warriors_in_cave >= 3 and step > 3:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Separate: must return to village for food vs can stay and act
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_act = [c for c in components if c.steps_since_meal < 4]

        for c in must_return:
            environment.assign_group(c, "village")

        if not can_act:
            return

        warriors_act = [c for c in can_act if c.role == "Warrior"]
        farmers_act = [c for c in can_act if c.role == "Farmer"]

        # Warriors: ALL attack (3 dmg each, critical to maintain pressure)
        for w in warriors_act:
            environment.assign_group(w, "attack")

        # Farmers: attack for extra damage if few warriors, otherwise rotate out
        if len(warriors_act) < 3:
            # Need every bit of damage
            for f in farmers_act:
                environment.assign_group(f, "attack")
        else:
            # Enough warriors attacking, send farmers back to eat/farm
            for f in farmers_act:
                environment.assign_group(f, "village")
```