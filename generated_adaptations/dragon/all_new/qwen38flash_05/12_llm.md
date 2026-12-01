

Looking at the failures:

1. **`test_no_invalid_assignments[initial_wheat=15,seed=1]`**: Assigning to "eat" when wheat is 0. Need to check wheat before assigning to eat.
2. **`test_all_assigned[initial_wheat=15,seed=1]`**: Michael unassigned because eating failed. Need fallback for when wheat is unavailable.
3. **`test_no_required_constraints_violated[initial_wheat=15,seed=1]`**: Need to reserve wheat for upcoming meals before spending on spawning.
4. **`test_no_required_constraints_violated_at_the_end[seed=3, no_initial_warriors]`**: Dragon not killed - need to maintain attack coverage better.

Key fixes:
- **Track remaining wheat** as meals are assigned, skip "eat" if wheat=0 (assign to "farm" instead)
- **Reserve wheat for upcoming meals** before spawning
- **Warriors eat at ssm>=2** to ensure they arrive at cave with ssm<=1 for 3 attacks
- **Cave: leave at ssm>=4** (already fixed), ensuring 3 attacks per trip when arriving ssm=1

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._attack_began = False

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Track wheat usage carefully
        remaining_wheat = wheat
        assigned_ids = set()

        # Count meals needed and sort by urgency (highest ssm first)
        sorted_by_urgency = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)

        # Phase 1: Assign meals (highest urgency first, only if wheat available)
        for c in sorted_by_urgency:
            needs_eat = False
            if c.role == "Warrior":
                # Warriors eat at ssm >= 2 so they can go to cave next step with ssm 0-1
                needs_eat = c.steps_since_meal >= 2
            else:
                # Farmers eat at ssm >= 4 (they can produce wheat while farming)
                needs_eat = c.steps_since_meal >= 4

            # Critical: ssm >= 5 means MUST eat now or starve
            if c.steps_since_meal >= 5:
                needs_eat = True

            if needs_eat and remaining_wheat >= 1:
                environment.assign_group(c, "eat")
                assigned_ids.add(id(c))
                remaining_wheat -= 1

        # Collect unassigned
        unassigned = [c for c in components if id(c) not in assigned_ids]
        warriors_free = [c for c in unassigned if c.role == "Warrior"]
        farmers_free = [c for c in unassigned if c.role == "Farmer"]

        # Phase 2: Reserve wheat for upcoming meals (villagers who will need to eat soon)
        # Villagers currently at ssm >= 1 will likely need to eat within 3 steps
        upcoming_meals = 0
        for c in components:
            if c.steps_since_meal >= 3:
                # Will need to eat very soon
                upcoming_meals += 1

        wheat_for_spawning = max(0, remaining_wheat - upcoming_meals)

        # Phase 3: Spawning decisions (only use farmers)
        spawn_pool = list(farmers_free)

        if total_warriors == 0 and len(spawn_pool) >= 2 and wheat_for_spawning >= 12:
            for c in spawn_pool[:2]:
                environment.assign_group(c, "spawn warrior")
            spawn_pool = spawn_pool[2:]
        elif total_warriors < 4 and len(spawn_pool) >= 2 and wheat_for_spawning >= 12:
            for c in spawn_pool[:2]:
                environment.assign_group(c, "spawn warrior")
            spawn_pool = spawn_pool[2:]
        elif total_villagers < 5 and len(spawn_pool) >= 2 and wheat_for_spawning >= 10:
            for c in spawn_pool[:2]:
                environment.assign_group(c, "spawn farmer")
            spawn_pool = spawn_pool[2:]

        # Phase 4: Warriors to cave or farm
        if not self._attack_began:
            if len(warriors_free) >= 2:
                for c in warriors_free:
                    environment.assign_group(c, "cave")
                warriors_free = []
                self._attack_began = True
            else:
                for c in warriors_free:
                    environment.assign_group(c, "farm")
                warriors_free = []
        else:
            target = min(3, total_warriors)
            deficit = max(0, target - warriors_in_cave)
            for i, c in enumerate(warriors_free):
                if i < deficit:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            warriors_free = []

        # Phase 5: Everyone remaining farms
        for c in spawn_pool:
            environment.assign_group(c, "farm")
        for c in warriors_free:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "village")
            return

        for c in components:
            if c.role == "Warrior":
                if c.steps_since_meal >= 4:
                    # Must leave now: arrives village ssm=5, eats ssm=0 (5<6 OK)
                    environment.assign_group(c, "village")
                else:
                    # ssm 1,2,3: attack (ssm becomes 2,3,4)
                    environment.assign_group(c, "attack")
            else:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 4
                    )
                    if warriors_attacking == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
```