

Looking at the failures, I can identify three key bugs:

1. **Unassigned components**: When wheat was insufficient for eating, `assign_group(c, "eat")` failed, leaving those components unassigned to any group.
2. **Wheat overcommitment**: Spawning consumed too much wheat, leaving nothing for upcoming meals.
3. **No farming fallback**: Components that couldn't eat were dropped entirely.

My revised strategy:
- **Track assignments explicitly** with an `assigned` set and a safety-net pass at the end.
- **Check wheat before eating**: `num_eat = min(len(eaters), wheat)`, assign the rest to `"farm"`.
- **Reserve wheat for meals**: only spawn when `remaining_wheat >= 12 + reserve`.
- **Keep at least 1–2 farmers farming** so wheat production never hits zero.
- **If no warriors exist**, send farmers to cave to prevent dragon healing.
- **Cave rotation**: return at `ssm >= 4`, always attack otherwise.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # --- Categorize by eating urgency ---
        eaters = []
        non_eaters = []
        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
            else:
                non_eaters.append(c)

        # --- Phase 1: Eating (respect wheat limit) ---
        assigned = set()
        num_eat = min(len(eaters), wheat)
        remaining_wheat = wheat - num_eat

        for i, c in enumerate(eaters):
            if i < num_eat:
                environment.assign_group(c, "eat")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # Split non-eaters by role
        warriors = [c for c in non_eaters if c.role == "Warrior"]
        farmers = [c for c in non_eaters if c.role == "Farmer"]
        others = [c for c in non_eaters if c.role not in ("Warrior", "Farmer")]

        # --- Phase 2: Send warriors to cave ---
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        warriors.sort(key=lambda c: c.steps_since_meal)

        if dragon_hp <= 10:
            to_cave = list(warriors)
        else:
            target = min(4, max(2, len(environment.warriors)))
            num_need = max(0, target - warriors_in_cave)
            to_cave = []
            for c in warriors:
                if len(to_cave) >= num_need:
                    break
                if c.steps_since_meal <= 2:
                    to_cave.append(c)
            for c in warriors:
                if len(to_cave) >= num_need:
                    break
                if c.steps_since_meal == 3 and id(c) not in set(id(x) for x in to_cave):
                    to_cave.append(c)

        to_cave_set = set(id(c) for c in to_cave)
        for c in to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        staying_warriors = [c for c in warriors if id(c) not in to_cave_set]

        # --- Phase 3: No warriors at all → send farmers to cave ---
        total_warriors = len(environment.warriors)
        if total_warriors == 0 and len(farmers) > 2:
            for c in farmers[:2]:
                environment.assign_group(c, "cave")
                assigned.add(id(c))
            farmers = farmers[2:]

        # Emergency: very low dragon HP → send surplus farmers
        if dragon_hp <= 6 and len(farmers) > 2:
            for c in farmers[2:]:
                environment.assign_group(c, "cave")
                assigned.add(id(c))
            farmers = farmers[:2]

        # --- Phase 4: Spawning warriors ---
        spawn_pool = staying_warriors + farmers + others
        total_pop = len(environment.warriors) + len(environment.farmers)
        eat_reserve = max(6, total_pop)

        while len(spawn_pool) >= 2 and remaining_wheat >= 12 + eat_reserve:
            farmers_in_pool = sum(1 for c in spawn_pool if c.role == "Farmer")
            if farmers_in_pool <= 2 and total_pop >= 4:
                break
            if farmers_in_pool == 0 and remaining_wheat < 25:
                break
            environment.assign_group(spawn_pool[0], "spawn warrior")
            environment.assign_group(spawn_pool[1], "spawn warrior")
            assigned.add(id(spawn_pool[0]))
            assigned.add(id(spawn_pool[1]))
            remaining_wheat -= 12
            spawn_pool = spawn_pool[2:]

        # --- Phase 5: Everyone remaining farms ---
        for c in spawn_pool:
            environment.assign_group(c, "farm")
            assigned.add(id(c))

        # Safety net: assign any missed component to farm
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```