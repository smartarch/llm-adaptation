

The previous version was too conservative - warriors were being held back to farm instead of attacking, and spawning was limited too much. The Dragon needs sustained 3-4 warrior attacks to die within 30 steps (net ~7 dmg/step with 4 warriors).

Key fixes:
1. **More aggressive spawning**: Up to 2 pairs per step early, with better food reservation math
2. **No holding warriors back**: All available warriors go to cave immediately
3. **Better food budget**: Count exactly who needs to eat in the next 2 steps (cave villagers at ssm≥3 will need to eat soon)
4. **Tighter rotation**: Leave cave at ssm≥4 (3-4 attack cycles per rotation)
5. **Simpler, more direct logic**: Less conditional branching, more direct assignment

```py
import generated_adaptations.base_classes.dragon as base

DragonHuntAdaptation = base.DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _count_upcoming_meals(self, environment):
        """Count villagers who will need to eat within next 1-2 steps."""
        upcoming = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal >= 3:
                upcoming += 1
            elif w.location == "Village" and w.steps_since_meal >= 3:
                upcoming += 1
        for f in environment.farmers:
            if f.location == "Cave" and f.steps_since_meal >= 3:
                upcoming += 1
            elif f.location == "Village" and f.steps_since_meal >= 3:
                upcoming += 1
        return upcoming

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_pop = len(environment.warriors) + len(environment.farmers)

        # Villagers who must eat NOW
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        # Villagers who are OK for now
        ok = [c for c in components if c.steps_since_meal < 4]

        # Assign hungry to eat (check wheat availability)
        wheat_remaining = wheat
        for c in must_eat:
            if wheat_remaining > 0:
                environment.assign_group(c, "eat")
                wheat_remaining -= 1
            else:
                # Can't eat - farm to produce wheat
                environment.assign_group(c, "farm")

        if not ok:
            return

        # How many upcoming meals we need to reserve for
        upcoming = self._count_upcoming_meals(environment)
        reserve = upcoming + 2  # small buffer
        surplus = max(0, wheat_remaining - reserve)

        warriors_ok = [c for c in ok if c.role == "Warrior"]
        farmers_ok = [c for c in ok if c.role == "Farmer"]

        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # --- Spawning warriors (aggressive early) ---
        target_warriors = 6
        spawn_done = 0
        if (surplus >= 12 and len(ok) >= 2
                and total_warriors < target_warriors and step <= 16):
            # Prefer spawning from warriors (they produce less wheat)
            # If not enough warriors, use surplus farmers
            pool = list(warriors_ok)
            # Keep at least 2 farmers for food production
            if len(pool) < 2:
                extra_farmers = farmers_ok[2:]
                pool += extra_farmers
            if len(pool) < 2 and len(farmers_ok) >= 2:
                # Desperate: use farmers from farming pool too
                pool += farmers_ok

            pairs_possible = len(pool) // 2
            pairs_needed = max(0, target_warriors - total_warriors) // 2 + 1
            pairs = min(pairs_possible, pairs_needed, 2)  # max 2 pairs per step

            for i in range(pairs):
                if surplus >= 12:
                    a, b = pool[2 * i], pool[2 * i + 1]
                    environment.assign_group(a, "spawn warrior")
                    environment.assign_group(b, "spawn warrior")
                    surplus -= 12
                    spawn_done += 2

            # Remove spawned from working pools
            if spawn_done > 0:
                spawned_ids = {id(pool[2 * i]) for i in range(pairs)}
                spawned_ids |= {id(pool[2 * i + 1]) for i in range(pairs)}
                warriors_ok = [c for c in warriors_ok if id(c) not in spawned_ids]
                farmers_ok = [c for c in farmers_ok if id(c) not in spawned_ids]

        # --- Farm: keep enough farmers for food ---
        # Need roughly 1 wheat per villager per 5 steps. 2-3 farmers produce 10-15 wheat/step.
        num_farm = min(len(farmers_ok), 3)
        if total_pop > 8:
            num_farm = min(len(farmers_ok), 4)
        # Early game with no warriors in cave, farm more
        if warriors_in_cave == 0 and step <= 4:
            num_farm = len(farmers_ok)

        for f in farmers_ok[:num_farm]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[num_farm:]

        # --- Warriors: ALL go to cave (no holding back!) ---
        for w in warriors_ok:
            environment.assign_group(w, "cave")

        # --- Surplus farmers: send to cave if enough warriors attacking ---
        for f in surplus_farmers:
            if warriors_in_cave >= 2 or step > 10:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Must leave at ssm >= 4 (travel step makes 5, eat step makes 6 - safe)
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_attack = [c for c in components if c.steps_since_meal < 4]

        for c in must_return:
            environment.assign_group(c, "village")

        if not can_attack:
            return

        # ALL who can stay and attack SHOULD attack (maintain DPS!)
        for c in can_attack:
            environment.assign_group(c, "attack")
```