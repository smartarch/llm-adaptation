

Looking at the failures, the critical issues are:

1. **Threshold bug**: Villagers in cave with `ssm >= 4` MUST go to village. My previous code used `>= 5`, which causes starvation. Timeline: leave at ssm=4 → arrive village ssm=5 → eat next step (safe). Leave at ssm=5 → arrive village ssm=6 → **starving!**
2. **Farmers going to cave** was harmful - they deal only 1 damage but consume wheat for meals. Should keep them farming.
3. **Not enough warriors attacking** to prevent dragon regen.

Strategy fix:
- Cave threshold: `ssm >= 4` (safe: arrive village at ssm=5, eat immediately)
- Village eat threshold: `ssm >= 4` (safe: eat now, ssm resets)
- Aggressive warrior spawning early, keep minimum 2 farmers
- Warriors rotate with ~5 attack steps per cycle, staggering ensures continuous coverage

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

        # Step 1: Must-eat villagers (ssm >= 4 is safe: eat now, ssm resets)
        must_eat = [v for v in components if v.steps_since_meal >= 4]
        free = [v for v in components if v.steps_since_meal < 4]
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat -= len(must_eat)

        free_farmers = [v for v in free if v.role == "Farmer"]
        free_warriors = [v for v in free if v.role == "Warrior"]

        # Step 2: Send all free warriors to cave immediately
        for w in free_warriors:
            environment.assign_group(w, "cave")

        # Step 3: Spawn logic - be very aggressive about spawning warriors
        # We want at least 3 warriors in cave for sustained attack
        want_warrior_spawn = (
            warriors_in_cave == 0
            or warriors_in_cave < 3
            or (total_villagers < 6 and step <= 10)
        )

        spawn_done = False
        if len(free_farmers) >= 2 and want_warrior_spawn:
            # Warrior spawn costs 12 wheat. Need reserve for meals.
            # Reserve: 1 wheat per villager (rough meal reserve over next few steps)
            reserve = max(2, total_villagers)
            if wheat >= 12 + reserve:
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                free_farmers = free_farmers[2:]
                wheat -= 12
                spawn_done = True

        # If very few villagers, also spawn a farmer for economy
        if not spawn_done and len(free_farmers) >= 2 and total_villagers <= 3 and wheat >= 10 + max(2, total_villagers):
            environment.assign_group(free_farmers[0], "spawn farmer")
            environment.assign_group(free_farmers[1], "spawn farmer")
            free_farmers = free_farmers[2:]
            wheat -= 10
            spawn_done = True

        # Step 4: Remaining farmers → farm (at least 1 farmer, rest farm too)
        for f in free_farmers:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # CRITICAL: ssm >= 4 means must leave NOW
            # Leave at ssm=4 → arrive village ssm=5 → eat next step → safe (never hits 6)
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1 and dragon_hp > 20:
                # Very low HP warrior retreats to survive (unless endgame)
                environment.assign_group(v, "village")
            else:
                # Attack the dragon - prevents regeneration
                environment.assign_group(v, "attack")
```