

Looking at the failures carefully:

1. **"Not enough wheat for a meal"** - I'm assigning eat without checking that enough wheat exists. Must track `environment.farm.wheat` and decrement for each eat/spawn before assigning.
2. **Unassigned components** - When an eat assignment would fail (no wheat), the component was never reassigned to farm.
3. **Dragon not killed** - Warriors not attacking consistently enough, starvation disrupting attacks.

The root issue: I must validate against `environment.farm.wheat` *before* assigning, not after. And every component needs a fallback assignment.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        # Start with actual wheat available
        avail_wheat = environment.farm.wheat

        # Gather global state
        all_villagers = []
        try:
            for v in environment.warriors:
                all_villagers.append(v)
        except (TypeError, AttributeError):
            pass
        try:
            for f in environment.farmers:
                all_villagers.append(f)
        except (TypeError, AttributeError):
            pass

        num_warriors = sum(1 for v in all_villagers if v.role == "Warrior")
        total_villagers = len(all_villagers)

        # Categorize: must-eat, warriors-to-cave, remaining (farmers + others)
        must_eat = []
        cave_warriors = []
        others = []

        for c in components:
            if c.steps_since_meal >= 3:
                # Needs to eat within this step or next
                must_eat.append(c)
            elif c.role == "Warrior":
                # Fresh warrior: send to cave to attack
                cave_warriors.append(c)
            else:
                others.append(c)

        # Build assignment map: id -> group
        assign = {}

        # 1) Assign eat (check wheat availability)
        for c in must_eat:
            if avail_wheat > 0:
                assign[id(c)] = "eat"
                avail_wheat -= 1
            else:
                # No wheat to eat; farm to generate wheat
                assign[id(c)] = "farm"

        # 2) Warriors go to cave to attack
        for c in cave_warriors:
            assign[id(c)] = "cave"

        # 3) Spawning from 'others' (farmers who are fresh enough to help)
        # Count meals that will be needed soon (villagers in cave with ssm>=3)
        future_meals = 0
        for v in all_villagers:
            if v.location == "Cave" and v.steps_since_meal >= 3:
                future_meals += 1

        spawn_pairs = len(others) // 2
        used_for_spawn = 0

        # Decide spawn type
        want_warriors = num_warriors < 4
        want_farmers = total_villagers < 6

        for p in range(spawn_pairs):
            if used_for_spawn + 2 > len(others):
                break
            c1 = others[used_for_spawn]
            c2 = others[used_for_spawn + 1]

            if want_warriors and avail_wheat >= 12:
                # Reserve wheat for future meals
                remaining_after = avail_wheat - 12
                if remaining_after >= future_meals:
                    assign[id(c1)] = "spawn warrior"
                    assign[id(c2)] = "spawn warrior"
                    avail_wheat -= 12
                    used_for_spawn += 2
                    num_warriors += 1  # will exist after spawn
                    want_warriors = num_warriors < 4
                    continue

            if want_farmers and avail_wheat >= 10:
                remaining_after = avail_wheat - 10
                if remaining_after >= future_meals:
                    assign[id(c1)] = "spawn farmer"
                    assign[id(c2)] = "spawn farmer"
                    avail_wheat -= 10
                    used_for_spawn += 2
                    total_villagers += 1
                    want_farmers = total_villagers < 6
                    continue

            # Couldn't afford spawn; just farm
            assign[id(c1)] = "farm"
            assign[id(c2)] = "farm"
            used_for_spawn += 2

        # Any leftover odd farmer goes to farm
        for i in range(used_for_spawn, len(others)):
            assign[id(others[i])] = "farm"

        # Final pass: assign all components (fallback to farm)
        for c in components:
            gid = assign.get(id(c), "farm")
            environment.assign_group(c, gid)

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Leave at ssm>=4: travel arrives village at ssm=5, eat at ssm=5 (safe)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                # Always attack to prevent dragon regen
                environment.assign_group(c, "attack")
```