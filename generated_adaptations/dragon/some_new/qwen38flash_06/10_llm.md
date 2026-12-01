

Looking at the failures, my previous code had a critical bug: it was sending warriors to cave at any counter < 4, which means warriors arriving at counter 3-4 could barely attack before being forced back (creating gaps where dragon regenerates). Also, all warriors went to cave at once, causing synchronized departures.

Key fixes:
1. **Stagger warrior deployment**: Only send warriors to cave if counter is low (0-1), and limit to 2 per step. This naturally staggers their attack windows.
2. **Proper cycle math**: A warrior at counter=0 going to cave arrives at counter=1, gets 3 attack steps (counter 1→2→3→4), then must leave at counter 4 (arrives village at 5, eats). Only send at low counter!
3. **Spawn warriors aggressively when none exist** (fixes `no_initial_warriors`).
4. **More conservative eating** (counter >= 3) to give buffer.
5. **Keep enough farmers** to produce food for the population.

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
        num_warriors_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        wheat = environment.farm.wheat

        # Priority 1: Eat if counter >= 3 (gives buffer so we never reach 6)
        eat_idx = set()
        for i, c in enumerate(components):
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "eat")
                eat_idx.add(i)

        remaining = [(i, c) for i, c in enumerate(components) if i not in eat_idx]

        # Priority 2: Spawn warriors aggressively (especially if no warriors exist)
        spawn_idx = set()
        # Reserve food: enough for current population to eat over next couple of steps
        reserve = max(total_pop, 4) + 2
        avail = max(0, wheat - reserve)

        # Want to have ~7 warriors ideally; spawn if we're missing warriors
        want_more_warriors = (num_warriors == 0) or (num_warriors < 7 and total_pop >= 3)

        if want_more_warriors and len(remaining) - len(spawn_idx) >= 2 and avail >= 12:
            # Prefer using farmers as spawn material (keeps warriors free)
            f_in_rem = [(i, c) for i, c in remaining if c.role == "Farmer" and i not in spawn_idx]
            rem_idx = [(i, c) for i, c in remaining if i not in spawn_idx]

            # Optional constraint: when < 5 villagers and 2 free farmers exist, spawn
            if len(f_in_rem) >= 2 and (total_pop < 5 or len(f_in_rem) > 2):
                environment.assign_group(components[f_in_rem[0][0]], "spawn warrior")
                environment.assign_group(components[f_in_rem[1][0]], "spawn warrior")
                spawn_idx.add(f_in_rem[0][0]); spawn_idx.add(f_in_rem[1][0])
            elif len(rem_idx) >= 2:
                environment.assign_group(components[rem_idx[0][0]], "spawn warrior")
                environment.assign_group(components[rem_idx[1][0]], "spawn warrior")
                spawn_idx.add(rem_idx[0][0]); spawn_idx.add(rem_idx[1][0])

        remaining2 = [(i, c) for i, c in remaining if i not in spawn_idx]
        warriors_r = [c for i, c in remaining2 if c.role == "Warrior"]
        farmers_r = [c for i, c in remaining2 if c.role == "Farmer"]

        # Priority 3: Keep 1-2 farmers farming for food production
        min_farm = 2 if total_pop <= 10 else 3
        min_farm = min(min_farm, len(farmers_r))

        for i, c in enumerate(farmers_r):
            if i < min_farm:
                environment.assign_group(c, "farm")
            else:
                # Extra farmers go to cave (their 1 dmg prevents 5 HP regen)
                environment.assign_group(c, "cave")

        # Priority 4: Staggered warrior deployment to cave
        # Only send warriors with low counter (0 or 1) so they get 3 full attack steps
        # Limit to 2 per step to maintain stagger
        warriors_low = [c for c in warriors_r if c.steps_since_meal <= 1]
        # Don't overwhelm cave - limit based on how many are already there
        # Want roughly equal number of warriors attacking vs cycling
        send_limit = max(1, 2)
        warriors_to_send = warriors_low[:send_limit]

        for c in warriors_to_send:
            environment.assign_group(c, "cave")

        # Priority 5: Warriors not sent - farm (counter 2, will eat next step)
        sent_set = set(id(c) for c in warriors_to_send)
        for c in warriors_r:
            if id(c) in sent_set:
                continue
            # Already assigned above? Check: warriors with counter 2+ will eat next turn
            # For now, have them farm (2 wheat) - they'll be forced to eat next step
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Must leave cave if counter >= 4 (arrive village at counter 5, eat to reset)
        # At counter 5 in cave: counter becomes 6 next step = starving. Must leave at 4.
        need_food = [c for c in components if c.steps_since_meal >= 4]
        for c in need_food:
            environment.assign_group(c, "village")

        # Everyone else attacks - critical to prevent dragon regen (5 HP/step)
        others = [c for c in components if c.steps_since_meal < 4]
        for c in others:
            environment.assign_group(c, "attack")
```