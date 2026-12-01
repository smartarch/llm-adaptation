

Looking at this game, I need to design a strategy that:
1. Builds up an attacking force quickly (prioritizing Warriors for 3 dmg)
2. Maintains continuous attacks on the Dragon (to prevent 5 HP/step regeneration after first hit)
3. Manages the eating cycle (eat within 6 steps) using rotation
4. Balances farming for wheat with attacking and spawning

**Strategy Design:**

- **Phase 1 (early steps):** Farm wheat aggressively, spawn Warriors (2 villagers → 12 wheat → 1 Warrior), keep everyone fed.
- **Phase 2 (mid game):** Deploy 3-5 Warriors to the cave and begin the attack. Once the Dragon is hit, never let it go unattacked.
- **Rotation system:** Warriors in the cave stay for ~4-5 steps then rotate out to village → eat → return. Stagger groups so Dragon is always under attack.
- **Safety rules:** Villagers in village eat at `steps_since_meal >= 4`; villagers in cave return to village at `steps_since_meal >= 4` (accounting for 1-step travel + 1-step eat = 6 total).
- **Priority in village:** eat → spawn warriors (early) → farm (keep 2-3 farmers) → send warriors/farmers to cave.

```py
import generated_adaptations.base_classes.dragon as base

DragonHuntAdaptation = base.DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        hungry = []
        ready = []
        for c in components:
            if c.steps_since_meal >= 4:
                hungry.append(c)
            else:
                ready.append(c)

        # Hungry villagers must eat now
        for c in hungry:
            environment.assign_group(c, "eat")

        if not ready:
            return

        # Count current forces in cave
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")
        total_in_cave = warriors_in_cave + farmers_in_cave

        wheat = environment.farm.wheat

        # --- Spawn Warriors early to build attack force ---
        spawn_targets = []
        if (wheat >= 12 and len(ready) >= 2
                and warriors_in_cave < 5 and step <= 14):
            # Spawn as many warrior pairs as we can while building
            max_pairs = min(len(ready) // 2, 2)
            # Only spawn if we still need more warriors
            needed = max(0, 5 - warriors_in_cave)
            max_pairs = min(max_pairs, max(0, (needed + 1) // 2))
            for i in range(max_pairs):
                spawn_targets.append(ready.pop(0))
                spawn_targets.append(ready.pop(0))

        for c in spawn_targets:
            environment.assign_group(c, "spawn warrior")

        if not ready:
            return

        # --- Keep 2-3 farmers farming for food production ---
        farmers_ready = [c for c in ready if c.role == "Farmer"]
        warriors_ready = [c for c in ready if c.role == "Warrior"]

        # Need at least 2 farmers farming to sustain the population
        min_farmers = 2
        num_to_farm = min(len(farmers_ready), max(min_farmers, 3))

        for i in range(num_to_farm):
            environment.assign_group(farmers_ready[i], "farm")

        # Remaining farmers: send to cave as backup (1 dmg) if food is plentiful
        surplus_farmers = farmers_ready[num_to_farm:]
        # Food reserve check: roughly 1 wheat per villager per 6 steps
        total_pop = len(environment.warriors) + len(environment.farmers)
        food_reserve_needed = (total_pop // 6) + 3

        for f in surplus_farmers:
            if wheat > food_reserve_needed + 5 and step > 3:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

        # --- Warriors: send to cave to attack ---
        for w in warriors_ready:
            environment.assign_group(w, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")
        total_in_cave = warriors_in_cave + farmers_in_cave

        # Separate those who must leave to eat vs those who can act
        must_leave = []
        can_stay = []
        for c in components:
            if c.steps_since_meal >= 4:
                must_leave.append(c)
            else:
                can_stay.append(c)

        # Villagers too hungry: return to village (1 travel + 1 eat = 6 steps max)
        for c in must_leave:
            environment.assign_group(c, "village")

        if not can_stay:
            return

        # --- Decide how many can rotate out vs stay attacking ---
        # We want ~4 warriors attacking at all times (for sustained DPS)
        target_attacking = min(5, max(3, len([w for w in environment.warriors if w.location == "Cave"])))

        # Count warriors among those who can stay
        warriors_can_stay = [c for c in can_stay if c.role == "Warrior"]
        farmers_can_stay = [c for c in can_stay if c.role == "Farmer"]

        # Warriors not yet at target count: send to village to rotate (eat)
        # Only rotate if we still have enough attackers
        num_warriors_to_rotate = 0
        if len(warriors_can_stay) > target_attacking:
            num_warriors_to_rotate = len(warriors_can_stay) - target_attacking

        # Also, if a warrior has been in cave 3+ steps, rotate for safety
        for i, w in enumerate(warriors_can_stay):
            if i < num_warriors_to_rotate or w.steps_since_meal >= 3:
                # Only rotate if at least 3 warriors will remain attacking
                remaining_attacking = len(warriors_can_stay) - (i + 1) + (num_warriors_to_rotate - i - 1 if i < num_warriors_to_rotate else 0)
                if remaining_attacking >= 2:
                    environment.assign_group(w, "village")
                else:
                    environment.assign_group(w, "attack")
            else:
                environment.assign_group(w, "attack")

        # Farmers in cave: 1 dmg each, keep them attacking if few warriors
        for f in farmers_can_stay:
            if len(warriors_can_stay) >= 4:
                # Enough warriors attacking, farmer can go eat/farm
                environment.assign_group(f, "village")
            else:
                environment.assign_group(f, "attack")
```