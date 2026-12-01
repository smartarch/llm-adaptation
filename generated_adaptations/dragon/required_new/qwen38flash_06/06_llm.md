

Looking at the failures:

1. **Food management**: Spawning warriors consumed too much wheat, leaving none for upcoming meals. I need to check `wheat - spawn_cost - current_eats >= upcoming_meals + buffer` before spawning.
2. **Starvation**: Villagers in cave need to leave at `ssm >= 4` (travel step → ssm=5 → eat, safe). At `ssm >= 5` they'd starve.
3. **Speed**: Need more aggressive but sustainable warrior deployment with staggered rotations.

Key strategy changes:
- Tight food budget: reserve wheat for all villagers who will need to eat in the next 1-2 steps
- Cave return threshold at ssm=4 (not 3) to maximize attack time
- Limit spawning to when surplus wheat can cover it without risking meals
- Stagger cave deployments for continuous attack coverage
- More warriors (target 6) for 4-at-a-time rotation with ~67% duty cycle

```py
import generated_adaptations.base_classes.dragon as base

DragonHuntAdaptation = base.DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat

        # Count how many villagers will need to eat in the NEXT step
        # (cave villagers with ssm>=4 will travel and need to eat next step)
        upcoming_meals = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal >= 3:
                upcoming_meals += 1
        for f in environment.farmers:
            if f.location == "Cave" and f.steps_since_meal >= 3:
                upcoming_meals += 1

        # Categorize village villagers by hunger
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        ok = [c for c in components if c.steps_since_meal < 4]

        # Eat those who must eat now (highest priority)
        wheat_left = wheat
        for c in must_eat:
            if wheat_left > 0:
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                # No food: farm to produce wheat (they are in danger but can't eat)
                environment.assign_group(c, "farm")

        if not ok:
            return

        # Reserve wheat for upcoming meals plus small buffer
        reserve = upcoming_meals + 1
        surplus = max(0, wheat_left - reserve)

        # Counts
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        farmers_ok = [c for c in ok if c.role == "Farmer"]
        warriors_ok = [c for c in ok if c.role == "Warrior"]

        # --- Spawn warriors when we have surplus and need more ---
        target_warriors = 6
        max_spawn_pairs = 1  # Conservative: 1 pair per step

        can_spawn = (
            surplus >= 12
            and total_warriors < target_warriors
            and len(ok) >= 2
            and step < 22
        )

        if can_spawn:
            # Build spawn pool: prefer warriors (less wheat production lost)
            pool = list(warriors_ok)
            # Add surplus farmers beyond minimum needed for farming
            surplus_farmers_for_pool = farmers_ok[2:]  # keep 2 for farming
            pool += surplus_farmers_for_pool

            if len(pool) >= 2 and surplus >= 12:
                a = pool[0]
                b = pool[1]
                environment.assign_group(a, "spawn warrior")
                environment.assign_group(b, "spawn warrior")
                spawned_ids = {id(a), id(b)}
                warriors_ok = [c for c in warriors_ok if id(c) not in spawned_ids]
                farmers_ok = [c for c in farmers_ok if id(c) not in spawned_ids]
                wheat_left -= 12

        if not (warriors_ok or farmers_ok):
            return

        # --- Farming: keep 2-3 farmers to sustain food production ---
        farm_need = 2
        # If food is tight, farm more
        if wheat_left < 8:
            farm_need = min(len(farmers_ok), 3)

        for f in farmers_ok[:farm_need]:
            environment.assign_group(f, "farm")

        surplus_farmers = farmers_ok[farm_need:]

        # --- Send warriors to cave ---
        # Stagger: don't send all at once to maintain attack rotation
        # Send up to 2 per step after initial wave
        for i, w in enumerate(warriors_ok):
            if step <= 3 or i < 2 or warriors_in_cave < 3:
                environment.assign_group(w, "cave")
            else:
                # Hold back: farm to produce wheat while waiting
                environment.assign_group(w, "farm")

        # --- Surplus farmers: send to cave only if warriors are attacking ---
        for f in surplus_farmers:
            if warriors_in_cave >= 3 and wheat_left > reserve + 10:
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Villagers who must return to eat
        must_return = [c for c in components if c.steps_since_meal >= 4]
        can_stay = [c for c in components if c.steps_since_meal < 4]

        # Return hungry villagers to village
        for c in must_return:
            environment.assign_group(c, "village")

        if not can_stay:
            return

        # Count warriors staying
        warriors_stay = [c for c in can_stay if c.role == "Warrior"]
        farmers_stay = [c for c in can_stay if c.role == "Farmer"]

        # Warriors: ALL attack (3 dmg each, need continuous pressure)
        for w in warriors_stay:
            environment.assign_group(w, "attack")

        # Farmers in cave: attack if few warriors, otherwise return to eat/farm
        if len(warriors_stay) < 3:
            for f in farmers_stay:
                environment.assign_group(f, "attack")
        else:
            for f in farmers_stay:
                environment.assign_group(f, "village")
```