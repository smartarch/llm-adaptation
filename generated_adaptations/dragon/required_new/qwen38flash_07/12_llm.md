

Looking at the failures, I see three distinct issues:

1. **Wheat check for eating**: Assigning to "eat" when wheat=0 is an invalid assignment. Must check wheat availability.
2. **Unassigned components**: When a villager couldn't be assigned to "eat" due to no wheat, they ended up unassigned.
3. **Future wheat reservation**: Need to reserve wheat for imminent eaters returning from the cave.
4. **Dragon not killed**: Need aggressive warrior deployment and spawning, plus emergency attackers to prevent 5 HP/step regen.

**Key design decisions:**
- Warriors in village: sm≥2 → eat (resets to optimal sm=0 cycle); sm≤1 → send to cave immediately
- Warriors in cave: sm≥4 → return to village; else → attack  
- Farmers in village: sm≥5 → eat; else available for farm/spawn/emergency attack
- Emergency farmer attacker if NOBODY would attack (saves 5 HP regen vs 1 dmg = 6 net benefit)
- Aggressive spawning: use 3+ farmers to spawn warriors whenever wheat allows
- Must verify wheat ≥ eaters count before assigning "eat"; fallback to "farm"

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat

        warriors_v = [c for c in components if c.role == "Warrior"]
        farmers_v = [c for c in components if c.role == "Farmer"]

        # Who is currently in the cave (attacks this step)
        in_cave = [c for c in environment.warriors if c.location == "Cave"] + \
                  [c for c in environment.farmers if c.location == "Cave"]

        # --- Categorize warriors ---
        # sm >= 2 in village: eat to reset cycle (going to cave at sm>=2 wastes a trip)
        # sm <= 1 in village: go to cave (arrives at sm<=2, can attack 2+ times)
        warriors_eat = [w for w in warriors_v if w.steps_since_meal >= 2]
        warriors_cave = [w for w in warriors_v if w.steps_since_meal < 2]

        # --- Categorize farmers ---
        # sm >= 5: MUST eat now or starve next step
        # sm < 5: available for farm/spawn/emergency-attack
        farmers_must_eat = [f for f in farmers_v if f.steps_since_meal >= 5]
        farmers_free = [f for f in farmers_v if f.steps_since_meal < 5]

        # --- Determine eating assignments respecting wheat ---
        # Sort must-eat by urgency (highest sm first)
        eaters_sorted = sorted(warriors_eat + farmers_must_eat,
                               key=lambda c: c.steps_since_meal, reverse=True)

        # Reserve wheat for cave dwellers who will need to eat soon
        # Cave dwellers at sm >= 4 are about to return and need wheat next step
        near_future_eaters = sum(1 for c in in_cave if c.steps_since_meal >= 4)
        # We won't consume their wheat (they eat from village pool next step)
        # But we should keep some buffer. For now, just ensure we don't overspend.

        actual_eaters = []
        remaining_wheat = wheat
        for c in eaters_sorted:
            if remaining_wheat >= 1:
                actual_eaters.append(c)
                remaining_wheat -= 1

        # Assign actual eaters
        for c in actual_eaters:
            environment.assign_group(c, "eat")

        # Those who couldn't eat (wheat exhausted) must be reassigned
        couldnt_eat = [c for c in eaters_sorted if c not in actual_eaters]
        # Send them to farm (they'll be hungry but produce wheat)
        for c in couldnt_eat:
            environment.assign_group(c, "farm")

        # --- Warriors to cave ---
        for w in warriors_cave:
            environment.assign_group(w, "cave")

        # --- Spawning: aggressively build warrior count ---
        # Need 2 farmers to spawn 1 warrior (cost 12 wheat). Keep >=1 farmer farming.
        while len(farmers_free) >= 3 and remaining_wheat >= 12:
            environment.assign_group(farmers_free[0], "spawn warrior")
            environment.assign_group(farmers_free[1], "spawn warrior")
            farmers_free = farmers_free[2:]
            remaining_wheat -= 12

        # --- Emergency attacker ---
        # If nobody will attack this step (no one in cave, no warriors sent to cave),
        # send a well-fed farmer to prevent 5 HP regen.
        will_attack = len(in_cave) + len(warriors_cave)
        if will_attack == 0 and len(farmers_free) > 0:
            # Pick farmer with lowest steps_since_meal (safest for a cave round-trip)
            farmers_free.sort(key=lambda f: f.steps_since_meal)
            if farmers_free[0].steps_since_meal <= 1:
                environment.assign_group(farmers_free[0], "cave")
                farmers_free = farmers_free[1:]

        # --- Remaining farmers farm ---
        for f in farmers_free:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                # Must leave: arrive village at sm=5, eat next step (sm->0). Safe.
                environment.assign_group(c, "village")
            else:
                # Always attack to deal damage and prevent dragon regen
                environment.assign_group(c, "attack")
```