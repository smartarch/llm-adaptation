

The key bugs are:
1. In cave: threshold for leaving should be `since >= 4` (not 5) - villagers MUST leave at since=4 since they arrive at village with since=5 and must eat before since=6 (starvation)
2. In village: warriors with since >= 2 shouldn't go to cave (they'd arrive with since=3 or worse, getting few/no useful attacks before having to leave)
3. Need to be much more aggressive about spawning warriors to get 3-4 attackers cycling continuously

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

        # Categorize villagers
        must_eat = []
        warriors_to_cave = []
        warriors_should_eat = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 4:
                # Critical: must eat NOW or starve soon
                must_eat.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 1:
                # Ready to go to cave (arrives with since <= 2, gets 2-3 attacks)
                warriors_to_cave.append(c)
            elif c.role == "Warrior":
                # since 2-3: not enough time for good attacks, eat to reset
                warriors_should_eat.append(c)
            else:
                farmers.append(c)

        # Priority 1: Critical eaters
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Priority 2: Warriors that should eat (since 2-3)
        for c in warriors_should_eat:
            environment.assign_group(c, "eat")

        # Remaining warriors ready for cave
        remaining_warriors = list(warriors_to_cave)

        # Priority 3: Spawn warriors aggressively
        # Target: 3-4 warriors for continuous coverage
        total_warr = len(all_warriors)
        remaining_farmers = list(farmers)

        # Spawn warrior if we're short on warriors
        if total_warr < 4 and len(remaining_farmers) >= 2:
            # After spawning: 2 villagers consumed, 1 new warrior appears. Net -1 villager.
            reserve_after = max(total_villagers - 1, 1)
            if wheat >= 12 + reserve_after:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]

        # Spawn farmer if population very low (maintain farm capacity)
        elif total_villagers < 5 and len(remaining_farmers) >= 2:
            reserve_after = max(total_villagers, 1)
            if wheat >= 10 + reserve_after:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]

        # Priority 4: Ready warriors go to cave
        for c in remaining_warriors:
            environment.assign_group(c, "cave")

        # Priority 5: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # MUST leave at since >= 4: travel takes 1 step, arrive village at since=5, eat that step.
            # If we wait until since=5, they arrive at since=6 → STARVED!
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP: retreat to avoid dying to dragon attacks
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise: ATTACK (prevents regen, deals damage)
            else:
                environment.assign_group(c, "attack")
```