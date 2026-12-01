

The seed=3 loss indicates warriors/farmers were dying faster than being replaced, and too few farmers meant wheat starvation crippled spawning. The fix: keep **3 farmers farming** for steady wheat (needed to feed everyone + keep spawning warriors to replace dragon casualties), only send surplus farmers to the cave when we have a strong warrior core, and continue aggressive warrior spawning with a proper wheat reserve so we never run out of food.

This sustains a continuous warrior rotation (the 6‑step eat cycle means we need ~2 warriors per active attacker), which produces net ~13 HP/step once ~12 warriors are cycling — killing in well under 30 steps.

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

        # --- MUST EAT: counter >= 4 (safe margin before starving at 6) ---
        eat_set = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                eat_set.add(id(c))

        free = [c for c in components if id(c) not in eat_set]

        # --- SPAWN warriors aggressively to replace losses ---
        target_warriors = 12
        spawn_set = set()

        if num_warriors < target_warriors:
            # Keep 1 meal reserve per villager; spend surplus on warrior spawns.
            while len([c for c in free if id(c) not in spawn_set]) >= 2 and wheat >= total_pop + 12:
                cands = [c for c in free if id(c) not in spawn_set]
                environment.assign_group(cands[0], "spawn warrior")
                environment.assign_group(cands[1], "spawn warrior")
                spawn_set.add(id(cands[0]))
                spawn_set.add(id(cands[1]))
                wheat -= 12

        remaining = [c for c in free if id(c) not in spawn_set]

        # --- Assign remaining villagers ---
        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        # Warriors: counter <= 2 -> cave (>=1 attack). counter 3 -> stay (eat next step).
        for c in warriors:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Farmers: 3 farming for stable wheat income. Surplus farmers only join the
        # cave when the warrior core is strong and wheat is plentiful (their 1 dmg
        # helps prevent regen, but food > 1 dmg when we need to keep spawning).
        min_farm = 3
        send_extra_to_cave = (num_warriors >= 8 and wheat >= 40)
        farm_count = 0
        for c in farmers:
            if farm_count < min_farm:
                environment.assign_group(c, "farm")
                farm_count += 1
            elif send_extra_to_cave and c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # --- MUST RETURN: counter >= 4 (arrive village ~5, eat; never hit 6) ---
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")

        # --- ATTACK: every remaining villager attacks (regen = 5 HP/step) ---
        for c in components:
            if c.steps_since_meal < 4:
                environment.assign_group(c, "attack")
```