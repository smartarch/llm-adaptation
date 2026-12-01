

Looking at the failures, I see three core issues:

1. **Wheat budget**: I must track total wheat consumption (eat + spawn) and never exceed available wheat
2. **All components must be assigned exactly once**: My filtering/phase logic left some unassigned
3. **Eating is absolute**: `s_s_m >= 4` in cave MUST go to village, no dragon HP exceptions

The key insight for winning: each warrior gets 2 attack steps per ~6-step cycle. Dragon has 0 regen when attacked. With 6+ warriors cycling, ~3 simultaneous attackers = 9 DPS, killing Dragon in ~11-15 attack steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Track remaining wheat budget to avoid invalid assignments
        wb = wheat

        # --- Phase 1: Feed villagers who MUST eat (s_s_m >= 4) ---
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        for c in must_eat:
            if wb >= 1:
                environment.assign_group(c, "eat")
                wb -= 1
            else:
                environment.assign_group(c, "farm")

        # --- Phase 2: Categorize rest by hunger level ---
        hungry = [c for c in components if c.steps_since_meal == 3]
        ok = [c for c in components if c.steps_since_meal <= 2]

        # Feed hungry warriors only if wheat is plentiful (they'd waste a cave trip otherwise)
        fed_ids = set()
        for c in hungry:
            if c.role == "Warrior" and wb >= 3:
                environment.assign_group(c, "eat")
                wb -= 1
                fed_ids.add(id(c))
        hungry_warriors = [c for c in hungry if c.role == "Warrior" and id(c) not in fed_ids]
        hungry_farmers = [c for c in hungry if c.role == "Farmer" and id(c) not in fed_ids]

        # --- Phase 3: Spawn warriors aggressively ---
        ok_warriors = [c for c in ok if c.role == "Warrior"]
        ok_farmers = [c for c in ok if c.role == "Farmer"]

        spawn_pool = ok_warriors + ok_farmers
        can_spawn = (wb >= 12
                     and len(spawn_pool) >= 2
                     and total_warriors < 8
                     and step <= 18)

        if can_spawn:
            environment.assign_group(spawn_pool[0], "spawn warrior")
            environment.assign_group(spawn_pool[1], "spawn warrior")
            wb -= 12
            spawned = {id(spawn_pool[0]), id(spawn_pool[1])}
            ok_warriors = [c for c in ok_warriors if id(c) not in spawned]
            ok_farmers = [c for c in ok_farmers if id(c) not in spawned]

        # --- Phase 4: Send warriors to cave ---
        # Target: keep 2-4 simultaneous attackers in cave
        if dragon_hp <= 8 or step >= 26:
            target = total_warriors
        elif total_warriors <= 1:
            target = 1
        elif total_warriors <= 3:
            target = 2
        elif total_warriors <= 5:
            target = 3
        else:
            target = 4

        need = max(0, target - warriors_in_cave)

        for w in ok_warriors:
            if need > 0:
                environment.assign_group(w, "cave")
                need -= 1
            else:
                environment.assign_group(w, "farm")

        # Hungry warriors that weren't fed: farm (they'll need to eat next step)
        for w in hungry_warriors:
            environment.assign_group(w, "farm")

        # --- Phase 5: All farmers farm ---
        for f in ok_farmers:
            environment.assign_group(f, "farm")

        for f in hungry_farmers:
            if wb >= 1:
                environment.assign_group(f, "eat")
                wb -= 1
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for c in components:
            # Absolute rule: s_s_m >= 4 must go to village to eat in time
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```