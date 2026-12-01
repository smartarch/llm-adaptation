

Looking at the persistent seed=3 failure, the core issue is **warriors dying faster than being replaced**. The dragon's counterattack (40% chance 1 dmg to everyone in cave, 20% chance eat one villager) kills warriors rapidly. My code wasn't spawning replacements fast enough because it used a `while` loop that consumed ALL free villagers, leaving nobody to farm and producing no wheat for future spawns.

Key fixes:
1. **Limit spawn pairs per step** to preserve at least 3 farmers for wheat production
2. **When pop < 5, prioritize spawning over farming** (fixes optional constraint AND builds faster)
3. **When no warriors exist, force warrior spawn using farmers** (fixes `no_initial_warriors`)
4. **Use lower wheat reserve** (just current eating count + 2) to enable more spawns
5. **All warriors at counter ≤ 2 go to cave immediately** — maximize attack window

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

        # --- MUST EAT: counter >= 4 (arrive from cave at counter ~4-5) ---
        eat_set = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                eat_set.add(id(c))

        num_eaters = len(eat_set)
        free = [c for c in components if id(c) not in eat_set]

        # --- SPAWN: build warrior force aggressively ---
        spawn_set = set()
        # Reserve: just enough for current meals + small buffer
        reserve = num_eaters + 2
        avail = max(0, wheat - reserve)

        # How many warrior spawns can we do?
        max_warrior_spawns = avail // 12
        # Limit so we keep enough people to farm
        # Keep at least 3 non-spawning villagers (for farming/eating later)
        can_spare = max(0, len(free) - 3)
        num_spawn_pairs = min(max_warrior_spawns, can_spare // 2)

        # When pop < 5, be more aggressive - keep only 1 person back
        if total_pop < 5:
            can_spare = max(0, len(free) - 1)
            num_spawn_pairs = min(max_warrior_spawns, can_spare // 2)

        # MUST spawn warrior if none exist
        if num_warriors == 0 and len(free) >= 2 and avail >= 12:
            num_spawn_pairs = max(1, num_spawn_pairs)

        # Execute spawns
        # Prefer using warriors as spawn material (they're less useful in village anyway)
        free_warriors = [c for c in free if c.role == "Warrior" and id(c) not in spawn_set]
        free_farmers = [c for c in free if c.role == "Farmer" and id(c) not in spawn_set]

        for _ in range(num_spawn_pairs):
            # Use 2 warriors first, then farmer+warrior, then 2 farmers
            pool = [c for c in free if id(c) not in spawn_set]
            if len(pool) < 2:
                break
            # Prefer warriors as spawn material
            w_pool = [c for c in pool if c.role == "Warrior"]
            if len(w_pool) >= 2:
                environment.assign_group(w_pool[0], "spawn warrior")
                environment.assign_group(w_pool[1], "spawn warrior")
                spawn_set.add(id(w_pool[0]))
                spawn_set.add(id(w_pool[1]))
            elif len(pool) >= 2:
                environment.assign_group(pool[0], "spawn warrior")
                environment.assign_group(pool[1], "spawn warrior")
                spawn_set.add(id(pool[0]))
                spawn_set.add(id(pool[1]))
            avail -= 12

        remaining = [c for c in free if id(c) not in spawn_set]

        # --- Assign remaining: warriors to cave, farmers to farm ---
        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        # Warriors: counter <= 2 -> cave (gets 2-3 attack steps before forced return)
        # counter == 3 -> stays in village (will eat next step at counter 4)
        for c in warriors:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Farmers: keep enough farming for wheat production
        # When pop < 5, ALL non-spawn farmers go to spawn (handled above)
        min_farm = 3 if total_pop >= 5 else 1
        farm_count = 0
        for c in farmers:
            if farm_count < min_farm:
                environment.assign_group(c, "farm")
                farm_count += 1
            elif c.steps_since_meal <= 1 and total_pop >= 6:
                # Only send extra farmers to cave when we have a solid warrior core
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # --- MUST RETURN: counter >= 4 (arrive village at 5, eat at 5 before starving at 6) ---
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")

        # --- ATTACK: every remaining villager attacks (regen = 5 HP/step!) ---
        for c in components:
            if c.steps_since_meal < 4:
                environment.assign_group(c, "attack")
```