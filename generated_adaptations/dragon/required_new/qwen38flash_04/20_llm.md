

The seed=3 failure shows the Dragon isn't killed - likely due to warrior deaths from dragon counterattacks reducing attack power, combined with not spawning enough replacements fast enough.

**Key improvements:**
1. **More aggressive warrior spawning** - track warrior count, spawn more if < 4, allow spawning with mixed farmer/warrior pairs when needed
2. **Lower endgame threshold** - dump everyone at dragon ≤ 25 OR step ≥ 22 (not 26)  
3. **Allow spawning farmers** too (10 wheat) to boost wheat production when warriors need replacement
4. **Don't over-reserve wheat** - reserve only 1-step's worth of meals, not multiple
5. **Be more permissive about cave stays** - if dragon is low, even low-HP warriors should keep attacking

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        assigned = set()
        remaining_wheat = wheat

        # Count current warriors (village + cave)
        total_warriors = len(environment.warriors)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        total_farmers = len(environment.farmers)
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # --- Phase 1: Eat (highest priority) ---
        for c in components:
            if c.steps_since_meal >= 4 and remaining_wheat >= 1:
                environment.assign_group(c, "eat")
                remaining_wheat -= 1
                assigned.add(c)

        available = [c for c in components if c not in assigned]
        if not available:
            return

        warriors_avail = [c for c in available if c.role == "Warrior"]
        farmers_avail = [c for c in available if c.role == "Farmer"]

        # --- Phase 2: Count next-step meals needed (reserve 1 step of meals) ---
        next_step_eaters = 0
        for c in environment.warriors:
            if c in assigned:
                continue
            if c.steps_since_meal == 4:
                next_step_eaters += 1
        for c in environment.farmers:
            if c in assigned:
                continue
            if c.steps_since_meal == 4:
                next_step_eaters += 1

        # --- Phase 3: Endgame dump ---
        if dragon_hp <= 25 or step >= 22:
            for c in warriors_avail + farmers_avail:
                if c not in assigned:
                    environment.assign_group(c, "cave")
                    assigned.add(c)
            for c in components:
                if c not in assigned:
                    if remaining_wheat >= 1:
                        environment.assign_group(c, "eat")
                        remaining_wheat -= 1
                    else:
                        environment.assign_group(c, "farm")
                    assigned.add(c)
            return

        # --- Phase 4: Send warriors to cave ---
        # If we have >= 2 warriors attacking or we're past buildup, send all
        # Otherwise, keep some for spawning if needed
        for w in warriors_avail:
            environment.assign_group(w, "cave")
            assigned.add(w)

        # --- Phase 5: Decide spawns ---
        # Goal: have at least 4-5 warriors in long run. Spawn aggressively.
        num_farmers = len(farmers_avail)
        num_spawns = 0

        # Only spawn if we have enough farmers AND enough surplus wheat
        while num_farmers - 2 * (num_spawns + 1) >= 1:
            test_farming = num_farmers - 2 * (num_spawns + 1)
            # Production: 5 per farming farmer; Cost: 12 per spawn
            test_end_wheat = remaining_wheat - 12 * (num_spawns + 1) + 5 * test_farming
            if test_end_wheat >= next_step_eaters:
                num_spawns += 1
            else:
                break
            # Stop spawning by mid-game
            if step >= 16:
                break
            # Stop if we already have enough warriors
            if total_warriors + num_spawns >= 5 and warriors_in_cave >= 3:
                break

        for i in range(num_spawns):
            environment.assign_group(farmers_avail[2 * i], "spawn warrior")
            environment.assign_group(farmers_avail[2 * i + 1], "spawn warrior")
            assigned.add(farmers_avail[2 * i])
            assigned.add(farmers_avail[2 * i + 1])

        # If we're short on warriors and have enough wheat, also spawn farmers
        if total_warriors < 3 and remaining_wheat - 12 * num_spawns >= 10 and num_farmers - 2 * num_spawns >= 2:
            environment.assign_group(farmers_avail[2 * num_spawns], "spawn farmer")
            environment.assign_group(farmers_avail[2 * num_spawns + 1], "spawn farmer")
            assigned.add(farmers_avail[2 * num_spawns])
            assigned.add(farmers_avail[2 * num_spawns + 1])

        # Remaining farmers farm
        for f in farmers_avail[2 * num_spawns:]:
            if f not in assigned:
                environment.assign_group(f, "farm")
                assigned.add(f)

        # --- Catch-all safety net ---
        for c in components:
            if c not in assigned:
                if remaining_wheat >= 1 and c.steps_since_meal >= 3:
                    environment.assign_group(c, "eat")
                    remaining_wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                assigned.add(c)

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp
        warriors_in_cave = sum(1 for c in environment.warriors if c.location == "Cave")

        for c in components:
            # Must leave cave at steps_since_meal >= 4
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Only retreat dying warriors if NOT endgame and we have backups
            elif c.hp <= 1 and dragon_hp > 20 and step < 20 and warriors_in_cave >= 3:
                environment.assign_group(c, "village")
            else:
                # Attack! Prevent regen.
                environment.assign_group(c, "attack")
```