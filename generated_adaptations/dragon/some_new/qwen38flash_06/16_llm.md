

Looking at the failures (seed=3, no_initial_warriors not winning), the issue is **not enough sustained warriors** — warriors die to dragon counterattacks and I wasn't spawning replacements fast enough or targeting enough warriors. Also only 1 spawn pair/step limited build-up speed.

Improvements:
- **Spawn multiple warrior pairs per step** when wheat allows, to recover from losses quickly.
- **Higher target warrior count** (12) for overwhelming sustained damage.
- **Prioritize warrior spawning** whenever warriors < target or none exist, using reserve = 1 meal/villager.
- **Send every free non-farmer villager (counter ≤ 2) to cave** to maximize attackers.
- Keep 2 farmers farming for steady wheat income.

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

        # --- MUST EAT: counter >= 4 (safe buffer before starving at 6) ---
        eat_set = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                eat_set.add(id(c))

        free = [c for c in components if id(c) not in eat_set]

        # --- SPAWN: aggressively build warriors ---
        # Reserve 1 meal per villager; spend surplus on spawns.
        target_warriors = 12
        spawn_set = set()

        want_more_warriors = (num_warriors < target_warriors)
        # Always try to spawn while we can afford it, prioritizing warriors.
        if want_more_warriors:
            while len([c for c in free if id(c) not in spawn_set]) >= 2:
                needed = total_pop + 12
                if wheat < needed:
                    break
                cands = [c for c in free if id(c) not in spawn_set]
                environment.assign_group(cands[0], "spawn warrior")
                environment.assign_group(cands[1], "spawn warrior")
                spawn_set.add(id(cands[0]))
                spawn_set.add(id(cands[1]))
                # spawn consumes wheat; reduce local wheat estimate
                wheat -= 12

        remaining = [c for c in free if id(c) not in spawn_set]

        # --- Assign remaining villagers ---
        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        # Warriors: counter <= 2 -> cave (get attacks in). counter 3 -> farm (eat next step).
        for c in warriors:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Farmers: keep 2 farming for steady wheat; rest with counter <= 2 go to cave
        # to add damage (1 dmg prevents 5 HP regen = net good).
        min_farm = 2
        farm_idx = 0
        for c in farmers:
            if farm_idx < min_farm:
                environment.assign_group(c, "farm")
                farm_idx += 1
            elif c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # --- MUST RETURN: counter >= 4 (arrive village at 5, eat; never reach 6) ---
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")

        # --- ATTACK: everyone else attacks to prevent 5 HP/step regen ---
        for c in components:
            if c.steps_since_meal < 4:
                environment.assign_group(c, "attack")
```