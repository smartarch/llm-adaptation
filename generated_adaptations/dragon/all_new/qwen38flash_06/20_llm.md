

The failures reveal two concrete bugs in my last revision:

1. **Invalid/unassigned spawns**: I checked `wheat >= cost + reserve` for both warrior and farmer spawns without decrementing `wheat` after the first planned spawn, so I assigned a second spawn when only one was affordable → invalid assignment → that villager ended unassigned.
2. **Starvation reserve violation**: My reserve didn't account for meals due *next step* after this step's eats/spawns/farming. The new (higher) farmer-spawn cap (5) and farmer-to-cave rule (P6) drained wheat below next step's required meals, and P6 also triggered the optional "farmers should stay in village" warning.

**Fixes**:
- Track a running `wheat_avail`, decremented by every planned eat and spawn.
- Compute `future_reserve` = villagers who will *must-eat next step* and weren't fed this step (village `sm==4` not eaten + cave `sm>=3` returning). Gate every spawn on `wheat_avail - cost >= future_reserve`.
- `sm>=5` eats only when wheat is actually available (otherwise unavoidable starvation, but no invalid assignment).
- Remove the farmer-to-cave desperation rule entirely.
- Keep caps moderate (warriors <7, farmers <4) so spawning never starves the economy.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)

        # Villagers located in the cave (read-only observation)
        cave_villagers = [w for w in all_warriors if w.location == "Cave"] + \
                         [f for f in all_farmers if f.location == "Cave"]

        assignments = {}

        # --- P1: MUST EAT (sm >= 5) when wheat is actually available ---
        wheat_avail = wheat
        for c in components:
            if c.steps_since_meal >= 5 and wheat_avail >= 1:
                assignments[c] = "eat"
                wheat_avail -= 1

        # future_reserve = villagers who MUST eat next step and are not fed this step.
        # In village: sm == 4 and not assigned eat -> will hit sm 5 next step.
        # In cave: sm >= 3 -> they will travel and need to eat soon (arrive ~sm 4-5).
        def compute_future_reserve():
            need = 0
            for c in components:
                if c.steps_since_meal >= 4 and assignments.get(c) != "eat":
                    need += 1
            for cv in cave_villagers:
                if cv.steps_since_meal >= 3:
                    need += 1
            return need

        # --- P2: Eat at sm == 4 if affordable without breaking next-step reserve ---
        for c in components:
            if c not in assignments and c.steps_since_meal >= 4:
                if wheat_avail - 1 >= compute_future_reserve():
                    assignments[c] = "eat"
                    wheat_avail -= 1

        remaining = [c for c in components if c not in assignments]

        # --- P3: Spawn warrior (more warriors => faster kill) ---
        if total_warriors < 7 and dragon_hp > 0:
            if wheat_avail - 12 >= compute_future_reserve():
                spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
                # Prefer using farmers as the breeding pair (warriors rotate better)
                farmers_in_pool = [c for c in spawn_pool if c.role == "Farmer"]
                pair = (farmers_in_pool[:2] if len(farmers_in_pool) >= 2
                        else spawn_pool[:2])
                if len(pair) >= 2:
                    assignments[pair[0]] = "spawn warrior"
                    assignments[pair[1]] = "spawn warrior"
                    wheat_avail -= 12
                    remaining = [c for c in remaining if c not in assignments]

        # --- P4: Spawn farmer if production is weak ---
        village_farmers_farming = sum(
            1 for c in components
            if c not in assignments and c.role == "Farmer"
        )
        if total_farmers < 4 and village_farmers_farming <= 3 and dragon_hp > 0:
            if wheat_avail - 10 >= compute_future_reserve():
                spawn_pool = [c for c in remaining if c.steps_since_meal <= 4 and c.hp >= 3]
                if len(spawn_pool) >= 2:
                    assignments[spawn_pool[0]] = "spawn farmer"
                    assignments[spawn_pool[1]] = "spawn farmer"
                    wheat_avail -= 10

        # --- P5: Send warriors to cave (never send farmers) ---
        # sm <= 1 normally: arrive cave sm <= 2 -> 2-3 attacks before return at sm 4.
        # Mid/late game: allow sm <= 2 then <= 3 for extra pressure.
        if dragon_hp <= 25:
            send_threshold, min_hp = 3, 2
        elif dragon_hp <= 60:
            send_threshold, min_hp = 2, 3
        else:
            send_threshold, min_hp = 1, 3

        remaining = [c for c in components if c not in assignments]
        warriors_to_send = sorted(
            [c for c in remaining if c.role == "Warrior"
             and c.steps_since_meal <= send_threshold and c.hp >= min_hp],
            key=lambda x: x.steps_since_meal
        )
        for w in warriors_to_send:
            assignments[w] = "cave"

        # --- P6: Everyone else farms ---
        for c in components:
            if c not in assignments:
                assignments[c] = "farm"

        for c, group in assignments.items():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            if dragon_hp <= 0:
                environment.assign_group(c, "village")
                continue
            # Leave before starving: sm=4 in cave -> village sm=5 -> eat (no HP loss)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue
            # Retreat when one dragon counter could kill us
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```