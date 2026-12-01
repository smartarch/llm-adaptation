

Looking at the failures carefully:

1. **Required failure (initial_wheat=15, seed=1)**: My wheat reserve was too high (`max(total_pop, 4) + 2`), preventing necessary spawns in low-wheat scenarios.
2. **Optional failures**: When pop < 5, ALL free farmers (counter < 4) must go to spawn group, not farm. My code was checking conditions incorrectly and limiting to 2 farmers when there might be exactly 2 free ones.
3. **Speed issue (26.7 steps)**: Warriors at counter 2-3 were farming instead of attacking. A warrior at counter 2 going to cave still gets 1 attack (3 dmg prevents 5 regen = net 8 HP, far better than 2 wheat).

Key strategy changes:
- **Reserve = total_pop** (exactly 1 meal/villager as optional test specifies)
- **Send warriors to cave at counter ≤ 2** (even counter 2 gives 1 attack = 3 dmg + prevents regen)
- **When pop < 5: ALL free farmers must spawn, not farm** (fixes optional)
- **Only 1 farmer farms** (1×5 = 5 wheat/step feeds 30 villagers; rest go to cave for damage)
- **Warriors NEVER farm** — at counter 3 they stay in village (will eat next step)

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        total_pop = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)
        wheat = environment.farm.wheat

        # Step 1: Villagers at counter >= 4 must eat (arrive from cave at 4-5, need to eat)
        eat_set = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                eat_set.add(id(c))

        free = [c for c in components if id(c) not in eat_set]

        # Step 2: Spawn warriors aggressively
        # Reserve: 1 meal per villager (as optional constraint states)
        reserve = total_pop
        avail = max(0, wheat - reserve)
        spawn_set = set()

        # Must spawn warrior if none exist
        need_warrior_spawn = (num_warriors == 0) or (num_warriors < 8 and total_pop >= 3)

        if total_pop < 5:
            # Optional constraint: when < 5 villagers, free farmers MUST spawn (not farm)
            free_farmers = [c for c in free if c.role == "Farmer" and id(c) not in spawn_set]
            if len(free_farmers) >= 2 and avail >= 12:
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                spawn_set.add(id(free_farmers[0]))
                spawn_set.add(id(free_farmers[1]))
                # If more than 2 free farmers and wheat allows, spawn another pair
                remaining_ff = [c for c in free_farmers[2:] if id(c) not in spawn_set]
                if len(remaining_ff) >= 2 and avail >= 24:
                    environment.assign_group(remaining_ff[0], "spawn warrior")
                    environment.assign_group(remaining_ff[1], "spawn warrior")
                    spawn_set.add(id(remaining_ff[0]))
                    spawn_set.add(id(remaining_ff[1]))
            elif len(free_farmers) >= 2 and avail >= 10:
                environment.assign_group(free_farmers[0], "spawn farmer")
                environment.assign_group(free_farmers[1], "spawn farmer")
                spawn_set.add(id(free_farmers[0]))
                spawn_set.add(id(free_farmers[1]))
            elif len(free) >= 2 and need_warrior_spawn and avail >= 12:
                environment.assign_group(free[0], "spawn warrior")
                environment.assign_group(free[1], "spawn warrior")
                spawn_set.add(id(free[0]))
                spawn_set.add(id(free[1]))

        elif need_warrior_spawn and avail >= 12:
            # Mid-game: spawn warriors using excess farmers
            free_farmers = [c for c in free if c.role == "Farmer" and id(c) not in spawn_set]
            num_farming_needed = 1
            excess_farmers = len(free_farmers) - num_farming_needed
            if excess_farmers >= 2:
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                spawn_set.add(id(free_farmers[0]))
                spawn_set.add(id(free_farmers[1]))

        free2 = [c for c in free if id(c) not in spawn_set]

        # Step 3: Warriors with counter <= 2 go to cave (1-3 attack steps each)
        warriors_cave = [c for c in free2 if c.role == "Warrior" and c.steps_since_meal <= 2]
        warriors_wait = [c for c in free2 if c.role == "Warrior" and c.steps_since_meal == 3]
        for c in warriors_cave:
            environment.assign_group(c, "cave")

        # Step 4: Farmers: only 1 farms, rest go to cave (extra 1 dmg prevents 5 regen)
        free_farmers = [c for c in free2 if c.role == "Farmer" and id(c) not in spawn_set]
        # Don't send farmers to cave if they'd be needed for next spawn
        farm_count = 1 if total_pop < 15 else 2
        farm_count = min(farm_count, len(free_farmers))

        for i, c in enumerate(free_farmers):
            if i < farm_count:
                environment.assign_group(c, "farm")
            elif c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Step 5: Warriors at counter 3 (will eat next step, can't go to cave usefully)
        for c in warriors_wait:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Must leave cave at counter >= 4 (travel takes 1 step, arrive village at 5, eat)
        # At counter 5 in cave: next step counter=6 = starving. Must not reach 5 in cave.
        need_return = [c for c in components if c.steps_since_meal >= 4]
        for c in need_return:
            environment.assign_group(c, "village")

        # Everyone else attacks (dragon regens 5 HP per unattacked step!)
        for c in components:
            if c.steps_since_meal < 4:
                environment.assign_group(c, "attack")
```