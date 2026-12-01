

Looking at the failures, I need to:

1. **Build faster**: The dragon isn't dying in time. I need more aggressive warrior spawning and an earlier attack start.
2. **Spawn a farmer at some point** for wheat economy (optional hint, but helps sustainability).
3. **Send warriors to cave even at s_m=2** if the cave needs attackers (better 1 attack than 0 and 5 HP regen).
4. **Simplify logic** to be more decisive and less conservative.

Key math: A warrior sent at s_m=0 gets 3 attacks per 6-step cycle. At s_m=1 gets 2 attacks per 5-step cycle. At s_m=2 gets 1 attack per 4-step cycle. For continuous attack coverage (2+ attackers), need 4-6 warriors staggered. Must build to 4+ warriors by step ~5.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        n_warriors = len(all_warriors)
        n_farmers = len(all_farmers)
        n_villagers = n_warriors + n_farmers
        w_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # Sort by hunger (most urgent first)
        remaining = sorted(components, key=lambda c: -c.steps_since_meal)
        assigned = set()

        # === 1) EAT: feed anyone with s_m >= 3 while wheat available ===
        for c in remaining:
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                wheat -= 1

        remaining = [c for c in remaining if id(c) not in assigned]
        if not remaining:
            return

        w_rem = [c for c in remaining if c.role == "Warrior"]
        f_rem = [c for c in remaining if c.role == "Farmer"]

        # === 2) SPAWN: aggressively build warrior count ===
        spawned = set()
        spare_wheat = max(0, wheat - n_villagers)  # reserve meals

        # Decide spawn target
        spawn_target = None
        spawn_cost = 0
        if n_warriors < 6 and spare_wheat >= 12 and len(remaining) >= 2:
            spawn_target = "spawn warrior"
            spawn_cost = 12
        elif n_villagers < 5 and spare_wheat >= 10 and len(remaining) >= 2:
            spawn_target = "spawn farmer"
            spawn_cost = 10

        if spawn_target:
            # Use farmers as spawn pool (don't waste warriors)
            pool = list(f_rem) + list(w_rem)
            for c in pool[:2]:
                environment.assign_group(c, spawn_target)
                spawned.add(id(c))
                wheat -= spawn_cost
                spare_wheat -= spawn_cost

        # If still have spare wheat and room, try a second spawn
        if spare_wheat >= 12 and len(remaining) > len(spawned) + 2 and n_warriors < 6:
            pool2 = [c for c in remaining if id(c) not in spawned]
            if len(pool2) >= 2:
                for c in pool2[:2]:
                    environment.assign_group(c, "spawn warrior")
                    spawned.add(id(c))

        remaining = [c for c in remaining if id(c) not in spawned]
        w_rem = [c for c in remaining if c.role == "Warrior"]
        f_rem = [c for c in remaining if c.role == "Farmer"]

        # === 3) WARRIORS: go to cave for attack ===
        # Determine how many attackers we need in cave
        # If cave is empty, send as many as possible even at s_m=2 (1 attack > 0 attacks + 5 regen)
        # If cave has attackers, send s_m<=1 for 2-3 attacks each
        for c in sorted(w_rem, key=lambda c: c.steps_since_meal):
            if dragon_hp > 0:
                threshold = 2 if w_in_cave == 0 else 1
                if c.steps_since_meal <= threshold:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "farm")

        # === 4) FARMERS: farm (or help finish) ===
        for c in f_rem:
            if 0 < dragon_hp <= 2 and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                # Must return: arrive village at s_m=5, eat. At s_m=5 stay → s_m=6 = starve
                environment.assign_group(c, "village")
            elif dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```