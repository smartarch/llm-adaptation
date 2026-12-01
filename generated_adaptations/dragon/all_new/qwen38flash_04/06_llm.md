

Looking at the failures, I see several issues:
1. Not killing the dragon fast enough (only 33% win rate) - need more warriors attacking more continuously
2. Warriors leaving cave too early (ssm >= 4 threshold) causing <2 attacks per visit
3. Not spawning warriors aggressively enough when wheat allows
4. Not having enough attack pressure to prevent dragon regeneration

Key changes:
- Use ssm >= 5 threshold in cave (gives warriors 3-5 attacks per visit, costs 1 HP/rotation which is acceptable)
- Much more aggressive early-game warrior spawning
- Ensure at least 3 warriors rotating for continuous attack coverage
- Keep minimum 1 farmer farming, send rest to cave in endgame
- Spawn farmers only when very few villagers exist

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # Classify components: must eat vs free
        must_eat = [v for v in components if v.steps_since_meal >= 4]
        free = [v for v in components if v.steps_since_meal < 4]

        # Assign eat first (critical)
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat -= len(must_eat)

        free_farmers = [v for v in free if v.role == "Farmer"]
        free_warriors = [v for v in free if v.role == "Warrior"]

        # Always send free warriors to cave immediately
        for w in free_warriors:
            environment.assign_group(w, "cave")

        # Determine if we want to spawn a warrior
        # Goal: get to 3-4 warriors in cave for continuous attack coverage
        want_spawn_warrior = (
            warriors_in_cave == 0
            or warriors_in_cave < 3
            or (warriors_in_cave < 4 and step <= 18)
            or (total_villagers < 5 and step <= 12)
        )

        # Try to spawn warrior with 2 farmers
        if len(free_farmers) >= 2 and want_spawn_warrior:
            # Need 12 wheat + enough reserve for upcoming meals
            meal_reserve = total_villagers  # rough: 1 wheat per villager per ~6 steps
            if wheat >= 12 + max(meal_reserve, 2):
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                free_farmers = free_farmers[2:]
                wheat -= 12

        # If very few villagers, also spawn a farmer (needs 10 wheat)
        if len(free_farmers) >= 2 and total_villagers < 4 and wheat >= 10 + total_villagers:
            environment.assign_group(free_farmers[0], "spawn farmer")
            environment.assign_group(free_farmers[1], "spawn farmer")
            free_farmers = free_farmers[2:]
            wheat -= 10

        # Assign remaining farmers: at least 1 farms, extras go to cave if endgame
        if free_farmers:
            endgame = dragon_hp <= 25 or (step >= 22 and dragon_hp <= 40)
            for i, f in enumerate(free_farmers):
                if endgame and i >= 1:
                    # Send extra farmers to cave for final push (1 dmg each, prevents regen)
                    environment.assign_group(f, "cave")
                else:
                    environment.assign_group(f, "farm")
        elif not must_eat and not free_warriors:
            # Edge case: nothing left, shouldn't happen but guard
            pass

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Must leave to eat before starving at ssm=6
            # At ssm=5, leave now. Arrive village ssm=6, eat immediately (lose 1 HP - acceptable)
            if v.steps_since_meal >= 5:
                environment.assign_group(v, "village")
            # Very low HP: retreat to survive (unless endgame - go down fighting)
            elif v.hp <= 1 and dragon_hp > 15:
                environment.assign_group(v, "village")
            else:
                # Attack! This prevents dragon regeneration
                environment.assign_group(v, "attack")
```