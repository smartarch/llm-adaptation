

Looking at the test failures and 0% win rate, I need to fundamentally rethink the approach. The core problems are:

1. **Warriors dying without replacement** - not spawning aggressively enough throughout the game
2. **Wheat calculation too complex** - the reserve logic blocked spawning
3. **Eat assignment failing** when wheat is 0

**New strategy:**
- Warriors cycle: village(sm=0) → cave(travel) → attack×3(sm=1,2,3) → village(travel at sm=4) → eat(sm=5) → repeat
- This gives 3 attacks per 6-step cycle per warrior
- Spawn warrior EVERY step if wheat ≥ 12 and 2+ villagers available (keeping 1+ farmer farming)
- Simple wheat check: just ensure `wheat >= num_eat_this_step + 12` before spawning
- Farmers NEVER go to cave - they farm or spawn
- Warriors in cave always attack unless sm≥4 or hp≤1

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_total = n_warriors + n_farmers

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # Step 1: Who must eat (sm >= 4 to prevent starvation)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # Step 2: Decide spawning. Need wheat for eating this step + spawn cost.
        # Farmers will produce wheat this step too (5 each), so be optimistic.
        num_eating = len(eat_list)
        # Approximate wheat available: current + farming income - eating cost
        est_wheat = wheat + sum(5 for c in farmers_rem if c.role == "Farmer") - num_eating

        # Spawn warrior if we have enough wheat and spare villagers
        # Keep at least 1 farmer for farming sustainability
        if est_wheat >= 12 and len(farmers_rem) >= 3 and n_warriors < 8:
            spawn_warrior = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))
        elif est_wheat >= 10 and len(farmers_rem) >= 3 and n_total < 6:
            # Spawn farmer to grow economy when we have enough villagers
            spawn_farmer = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_farmer:
                done_ids.add(id(c))

        # Step 3: Warriors in village → send to cave if safe (sm <= 3, hp >= 2)
        for c in warriors_rem:
            if c.hp >= 2 and c.steps_since_meal <= 3:
                cave_list.append(c)
                done_ids.add(id(c))
            elif c.steps_since_meal >= 4:
                # Should have been caught in step 1
                if c not in eat_list:
                    eat_list.append(c)
                    done_ids.add(id(c))
            else:
                # hp < 2 or sm > 3, eat to recover
                eat_list.append(c)
                done_ids.add(id(c))

        # Step 4: All remaining farmers farm
        for c in farmers_rem:
            if id(c) not in done_ids:
                farm_list.append(c)
                done_ids.add(id(c))

        # Safety net: unassigned go to farm
        for c in components:
            if id(c) not in done_ids:
                farm_list.append(c)

        # Execute all assignments
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior:
            environment.assign_group(c, "spawn warrior")
        for c in spawn_farmer:
            environment.assign_group(c, "spawn farmer")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        attack = []
        go_village = []
        done_ids = set()

        for c in components:
            # Must return to eat before starving
            if c.steps_since_meal >= 4:
                go_village.append(c)
                done_ids.add(id(c))
            # Too weak, dragon will kill them
            elif c.hp <= 1:
                go_village.append(c)
                done_ids.add(id(c))
            # Farmers don't belong in cave - low damage, fragile
            elif c.role == "Farmer":
                go_village.append(c)
                done_ids.add(id(c))
            # Healthy warriors attack the dragon
            else:
                attack.append(c)
                done_ids.add(id(c))

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        # Safety: unassigned warriors attack
        for c in components:
            if id(c) not in done_ids:
                environment.assign_group(c, "attack")
```