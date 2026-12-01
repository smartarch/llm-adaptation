

Looking at the failures, the key issues are:
1. Seed=3 consistently fails - we're not killing the dragon fast enough
2. Warriors arriving in cave simultaneously causes synchronized gaps (all leave at same time)
3. Need more aggressive spawning and staggered cave entries

The mathematical analysis shows: with a 6-step hunger cycle (eat→travel→3 attacks→travel), each warrior provides 3 attacks per 6 steps. For continuous coverage with 3+ attackers, we need ~6 warriors perfectly staggered. The fix: send warriors to cave **one at a time** to create natural staggering, spawn much more aggressively, and don't retreat low-HP warriors (they'll likely die either way - better to get one more attack).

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

        # Target: keep 4+ warriors for staggered attacks, aim for 6 total
        # With 6 warriors staggered 1 step apart, ~3 attack every step → 9 DPS - 5 regen = 4 net
        # 100 HP / 4 net = 25 steps of attacking. Need ~5 steps setup. Tight but doable.

        # Categorize villagers
        urgent_eat = []  # since >= 4: MUST eat now
        warriors_can_eat = []  # warriors with since 2-3: eat to reset
        warriors_ready = []  # warriors with since 0-1: ready for cave
        farmers = []  # all farmers

        for c in components:
            if c.steps_since_meal >= 4:
                urgent_eat.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 1:
                warriors_ready.append(c)
            elif c.role == "Warrior":
                warriors_can_eat.append(c)
            else:
                farmers.append(c)

        # Priority 1: Must eat (prevents starvation)
        for c in urgent_eat:
            environment.assign_group(c, "eat")

        # Priority 2: Warriors that should eat (since 2-3, will be ready soon)
        for c in warriors_can_eat:
            environment.assign_group(c, "eat")

        remaining_farmers = list(farmers)

        # Priority 3: Spawn warriors VERY aggressively
        # Target 6 warriors total for continuous attack coverage
        if total_warr < 6 and len(remaining_farmers) >= 2:
            # Need 12 wheat for warrior spawn + enough food reserve
            reserve_needed = max(total_villagers - 1, 1)
            if wheat >= 12 + reserve_needed:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
        # Also use warriors to spawn if no farmers available and very few warriors
        elif total_warr <= 1:
            # Desperate: use any pair to spawn warrior
            all_non_eating = [c for c in components if c not in urgent_eat]
            if len(all_non_eating) >= 2 and wheat >= 12:
                # Use warriors first (they'll respawn), keep farmers for food
                spawn_pool = sorted(all_non_eating, key=lambda x: 0 if x.role == "Warrior" else 1)
                for c in spawn_pool[:2]:
                    environment.assign_group(c, "spawn warrior")
                # Remove from remaining pools
                remaining_farmers = [f for f in remaining_farmers if f not in spawn_pool[:2]]
                warriors_ready = [w for w in warriors_ready if w not in spawn_pool[:2]]

        # Priority 3b: Spawn farmer for economy if very few total villagers
        elif total_villagers < 6 and len(remaining_farmers) >= 2 and wheat >= 10 + max(total_villagers, 1):
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn farmer")
            remaining_farmers = remaining_farmers[2:]

        # Priority 4: Send warriors to cave - STAGGER (max 1-2 per step)
        # Only send if we don't already have enough in cave
        target_in_cave = min(4, max(2, total_warr - 2))
        warriors_to_send = min(len(warriors_ready), max(0, target_in_cave - warriors_in_cave))
        # At least send 1 if none in cave and someone is ready
        if warriors_in_cave == 0 and len(warriors_ready) > 0:
            warriors_to_send = max(1, warriors_to_send)

        for c in warriors_ready[:warriors_to_send]:
            environment.assign_group(c, "cave")

        # Remaining ready warriors stay (next step they'll still be since <= 2, still can go)
        for c in warriors_ready[warriors_to_send:]:
            # They're since 0-1, if we wait 1 step they're since 1-2 (still OK for 2+ attacks)
            # But if they wait 2 steps they're since 2-3 (only 1 attack). So limit waiting.
            # If since == 0, they can wait 1 step. If since == 1, must go now.
            if c.steps_since_meal == 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Priority 5: Farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # MUST leave at since >= 4 (arrive village since=5, eat there)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Attack even with low HP - better to deal damage before dying
            # Only retreat if truly can't do anything useful
            else:
                environment.assign_group(c, "attack")
```