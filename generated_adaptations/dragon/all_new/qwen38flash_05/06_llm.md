

Looking at the issues:

1. **Dragon not killed**: Need more aggressive attack strategy - warriors must attack 3 times per trip, and I need continuous attack coverage
2. **Warriors not attacking 2+ times**: Warriors arrive in cave with high `steps_since_meal` and get immediately sent back. Fix: only send warriors to cave when `steps_since_meal <= 1`, and keep them attacking until `steps_since_meal >= 4`
3. **Dragon regen**: Key insight - dragon only regens if NOBODY attacks. If we attack every step, no regen. With 3 warriors cycling (3 attacks each per 6-step cycle), we get ~1.5 attackers/step = 4.5 dmg/step net (minus 0 regen since always attacking).

Strategy:
- Warriors cycle: eat→cave→attack×3→village→eat (6 steps, 3 attacks)
- 3-4 warriors staggered ensures continuous attack coverage
- Only send warriors to cave when `steps_since_meal <= 1` (guarantees 3 attacks before must leave)
- Aggressive warrior spawning early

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
        warriors_in_village = sum(1 for w in environment.warriors if w.location == "Village")

        # Count meals needed to plan wheat usage
        eaters = [c for c in components if c.steps_since_meal >= 2]
        meals_needed = len(eaters)
        wheat_after_meals = wheat - meals_needed

        # Phase 1: Assign eaters (must eat to avoid starvation)
        # Warriors eat when steps >= 2 to be ready for cave trip
        # Farmers eat when steps >= 4 (or 3 if wheat is abundant)
        for c in components:
            if c.role == "Warrior" and c.steps_since_meal >= 2:
                environment.assign_group(c, "eat")
            elif c.role == "Farmer" and c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")

        # Phase 2: Spawning decisions (only if we have enough wheat after meals)
        remaining_components = [c for c in components
                                if not (c.role == "Warrior" and c.steps_since_meal >= 2)
                                and not (c.role == "Farmer" and c.steps_since_meal >= 4)]

        # Try to spawn warriors aggressively
        spawned = False
        if total_warriors < 4 and wheat_after_meals >= 12:
            # Need 2 farmers/warriors to spawn, prefer using farmers
            spawn_candidates = [c for c in remaining_components if c.role == "Farmer"]
            if len(spawn_candidates) >= 2:
                for c in spawn_candidates[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_components = [c for c in remaining_components if id(c) not in {id(sc) for sc in spawn_candidates[:2]}]
                spawned = True

        # If no warriors at all, spawn one immediately
        if not spawned and total_warriors == 0 and wheat_after_meals >= 12:
            spawn_candidates = [c for c in remaining_components if c.role == "Farmer"]
            if len(spawn_candidates) >= 2:
                for c in spawn_candidates[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_components = [c for c in remaining_components if id(c) not in {id(sc) for sc in spawn_candidates[:2]}]
                spawned = True

        # If few villagers and wheat available, spawn a farmer for food
        if not spawned and total_villagers < 5 and wheat_after_meals >= 10:
            spawn_candidates = [c for c in remaining_components if c.role == "Farmer"]
            if len(spawn_candidates) >= 2:
                for c in spawn_candidates[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_components = [c for c in remaining_components if id(c) not in {id(sc) for sc in spawn_candidates[:2]}]
                spawned = True

        # Phase 3: Warriors to cave or farm
        warriors_to_cave = []
        for c in remaining_components:
            if c.role == "Warrior" and c.steps_since_meal <= 1:
                warriors_to_cave.append(c)
            elif c.role == "Warrior":
                # steps_since_meal is 0 or 1 handled above, shouldn't reach here
                # but just in case steps < 2
                warriors_to_cave.append(c)

        if not self._attack_began:
            # Start attack when we have enough warriors (>=3 ideally, or after step 8)
            if (total_warriors >= 3 and len(warriors_to_cave) >= 2) or step >= 10:
                if len(warriors_to_cave) >= 1:
                    for c in warriors_to_cave:
                        environment.assign_group(c, "cave")
                    warriors_to_cave = []
                    self._attack_began = True
                else:
                    for c in warriors_to_cave:
                        environment.assign_group(c, "farm")
                    warriors_to_cave = []
            else:
                # Wait in village, farm
                for c in warriors_to_cave:
                    environment.assign_group(c, "farm")
                warriors_to_cave = []
        else:
            # Maintain rotation: target ~3 warriors in cave
            target_in_cave = min(3, max(1, total_warriors))
            deficit = max(0, target_in_cave - warriors_in_cave)
            for i, c in enumerate(warriors_to_cave):
                if i < deficit:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            warriors_to_cave = []

        # Phase 4: Farmers farm
        for c in remaining_components:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")

        # Phase 5: Safety - ensure nothing is unassigned
        # This shouldn't happen with the logic above but guard against edge cases
        all_ids = {id(c) for c in components}
        # If any farmer with steps 2-3 wasn't handled (eat threshold was 4)
        for c in components:
            # Farmers with steps 2-3 who weren't spawned or eating should farm
            pass  # They're handled in Phase 4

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
                    # Must leave now: arrive village at steps 5, eat next step
                    environment.assign_group(c, "village")
                else:
                    # steps 1, 2, or 3: attack (gives 3 attacks per trip if arrived at steps 1)
                    environment.assign_group(c, "attack")
            else:
                # Farmer in cave: leave if possible, attack only if desperate
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    # Check if we really need this farmer to attack
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 4
                    )
                    if warriors_attacking == 0 and dragon.hp > 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
```