

Looking at the failures, I see several critical bugs:

1. **Spawn wheat validation**: My wheat budget tracking doesn't match what the environment checks - it validates against `environment.farm.wheat` directly, so I must check this value before assigning spawns.
2. **Unassigned components**: When spawn assignment is rejected by the environment, those components end up unassigned because I already "consumed" them from the farm list.
3. **Dragon not killed**: Not aggressive enough with warrior attacks.

The fix: Be very explicit about wheat budget, only spawn if clearly affordable against `environment.farm.wheat`, and ensure every component gets exactly one assignment. Warriors should always go to cave when fresh. Farmers should always farm.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        start_wheat = environment.farm.wheat

        # Gather info about all villagers
        try:
            all_warriors = list(environment.warriors)
        except (TypeError, AttributeError):
            all_warriors = []
        try:
            all_farmers = list(environment.farmers)
        except (TypeError, AttributeError):
            all_farmers = []

        total_villagers = len(all_warriors) + len(all_farmers)

        # --- Phase 1: Categorize each component ---
        eat_must = []      # ssm >= 4: must eat now
        eat_urgent = []    # ssm == 3: should eat this step
        cave_warriors = [] # warriors with ssm <= 2: send to cave
        farm_pool = []     # farmers (and stuck warriors) that will farm

        for c in components:
            if c.steps_since_meal >= 4:
                eat_must.append(c)
            elif c.steps_since_meal == 3:
                eat_urgent.append(c)
            elif c.role == "Warrior":
                if c.steps_since_meal <= 2:
                    cave_warriors.append(c)
                else:
                    eat_urgent.append(c)
            else:
                farm_pool.append(c)

        # --- Phase 2: Decide on spawning from farm_pool ---
        num_spawn_w = 0
        num_spawn_f = 0

        # Count eating costs (each eat = 1 wheat)
        eat_cost = len(eat_must) + len(eat_urgent)

        # Reserve wheat for villagers elsewhere who will need to eat soon
        reserve = 0
        for v in all_warriors + all_farmers:
            if v.location == "Cave" and v.steps_since_meal >= 3:
                reserve += 1

        # Warriors count
        warriors_count = len(all_warriors)

        # Try to spawn warriors (cost 12 each, need 2 from farm_pool)
        # Be very conservative: check against start_wheat
        while len(farm_pool) >= 2 * (num_spawn_w + num_spawn_f + 1):
            if warriors_count < 4:
                # Want more warriors
                if start_wheat >= eat_cost + reserve + (num_spawn_w + 1) * 12 + num_spawn_f * 10:
                    num_spawn_w += 1
                else:
                    break
            elif total_villagers < 6:
                # Need more villagers
                if start_wheat >= eat_cost + reserve + num_spawn_w * 12 + (num_spawn_f + 1) * 10:
                    num_spawn_f += 1
                else:
                    break
            else:
                break

        # --- Phase 3: Assign all components ---
        # Assign must-eat first (they'll starve if they don't eat now)
        assigned = set()

        for c in eat_must:
            environment.assign_group(c, "eat")
            assigned.add(id(c))

        for c in eat_urgent:
            environment.assign_group(c, "eat")
            assigned.add(id(c))

        # Assign warriors to cave
        for c in cave_warriors:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        # Assign spawning from farm_pool (using actual components)
        farm_remaining = list(farm_pool)

        for _ in range(num_spawn_w):
            if len(farm_remaining) >= 2:
                c1 = farm_remaining.pop(0)
                c2 = farm_remaining.pop(0)
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                assigned.add(id(c1))
                assigned.add(id(c2))

        for _ in range(num_spawn_f):
            if len(farm_remaining) >= 2:
                c1 = farm_remaining.pop(0)
                c2 = farm_remaining.pop(0)
                environment.assign_group(c1, "spawn farmer")
                environment.assign_group(c2, "spawn farmer")
                assigned.add(id(c1))
                assigned.add(id(c2))

        # All remaining components go to farm
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            # Leave cave at ssm >= 4: arrive village at ssm=5, eat at ssm=5 (safe, < 6)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```