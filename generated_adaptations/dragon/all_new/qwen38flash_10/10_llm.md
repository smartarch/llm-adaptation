

Looking at the failures, the core issues are:
1. Warriors arrive at cave with high `steps_since_meal` and get immediately sent back (only 0-1 attacks)
2. Not enough warriors maintained in cave for continuous attack coverage
3. Dragon regen (5/step) outpaces damage during gaps

**Key fix**: Only send warriors to cave when `since <= 2` so they arrive with `since <= 3`, guaranteeing at least 2 attacks before returning. Also need aggressive warrior spawning and continuous attack coverage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
import abc


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        total_warr = len(all_warriors)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")
        warriors_in_village = total_warr - warriors_in_cave

        # Categorize
        eaters = []
        warriors_can_fight = []
        warriors_too_hungry = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 3:
                eaters.append(c)
            elif c.role == "Warrior":
                warriors_can_fight.append(c)
            else:
                farmers.append(c)

        # Priority 1: Eat (must eat to be useful)
        for c in eaters:
            environment.assign_group(c, "eat")

        # Remaining pool after eaters
        remaining_farmers = list(farmers)
        remaining_warriors = list(warriors_can_fight)

        # Priority 2: Spawn warriors aggressively
        # Target: have at least 3 warriors total for rotation
        spawned = False
        if total_warr < 3 and len(remaining_farmers) >= 2 and wheat >= 12:
            # Reserve wheat for feeding: after spawn we lose 2 villagers, gain 1 → net -1
            # Need enough wheat for remaining villagers + 12 spawn cost
            remaining_after_spawn = max(total_villagers - 1, 1)
            if wheat >= 12 + remaining_after_spawn:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
                spawned = True

        # Also spawn if we have many farmers and low warriors (even if >= 3)
        if not spawned and total_warr < 4 and warriors_in_cave < 2 and len(remaining_farmers) >= 3 and wheat >= 12 + remaining_after_spawn if spawned else wheat >= 12 + max(total_villagers, 1):
            if len(remaining_farmers) >= 2 and wheat >= 12 + max(total_villagers - 1, 1):
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
                spawned = True

        # Priority 2b: Spawn farmer if population very low
        if not spawned and total_villagers < 4 and len(remaining_farmers) >= 2:
            reserve = max(total_villagers, 1)
            if wheat >= 10 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]
                spawned = True

        # Priority 3: Send ready warriors to cave (since <= 2 ensures arrival with since <= 3)
        for c in remaining_warriors:
            environment.assign_group(c, "cave")

        # Priority 4: Also send recently-ate warriors (from eaters group) - they're at since=0 after eating
        # They'll naturally be sent next step. No action needed now.

        # Priority 5: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        # Check global state
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        warriors_in_cave = [w for w in all_warriors if w.location == "Cave"]
        farmers_in_cave = [f for f in all_farmers if f.location == "Cave"]
        total_attacker_candidates = 0
        for w in warriors_in_cave:
            if w.hp > 1 and w.steps_since_meal < 6:
                total_attacker_candidates += 1
        for f in farmers_in_cave:
            if f.hp > 1 and f.steps_since_meal < 6:
                total_attacker_candidates += 1

        for c in components:
            # Must leave to eat: arrive village at since+1, eat there
            # Use since >= 5 so they attack at since 2,3,4 (or 1,2,3,4) before leaving
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            # Very low HP - retreat to avoid dying
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise ATTACK - prevent regen, deal damage
            else:
                environment.assign_group(c, "attack")
```