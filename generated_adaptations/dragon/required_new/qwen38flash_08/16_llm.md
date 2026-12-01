

Looking at the 0% win rate, my strategy is too passive. The dragon regens 5 HP/step only when NOT attacked - so I need continuous attack coverage. Each warrior gets 3 attacks per 6-step cycle. With 4-5 warriors staggered, I get 2-3 simultaneous attackers every step → 6-9 damage/step sustained, killing dragon in ~15 attack-steps after ramp-up.

Key fixes:
- **Send every non-urgent warrior to cave** (don't hold them back)
- **Spawn aggressively whenever wheat allows** (don't gate on "step <= X" too tightly)
- **Lower threshold for eat-vs-go** (s_s_m=3 should still go to cave, gets 1-2 attacks)
- **Farmers always farm** to fuel wheat economy for spawning

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        wb = wheat  # wheat budget tracker

        # --- Absolute: s_s_m >= 4 must eat (or starve next step) ---
        urgent = [c for c in components if c.steps_since_meal >= 4]
        for c in urgent:
            if wb >= 1:
                environment.assign_group(c, "eat")
                wb -= 1
            else:
                environment.assign_group(c, "farm")

        rest = [c for c in components if c.steps_since_meal <= 3]

        # --- Endgame rush: dragon nearly dead, everyone attacks ---
        if dragon_hp <= 12:
            for c in rest:
                if c.steps_since_meal <= 2:
                    environment.assign_group(c, "cave")
                elif wb >= 1:
                    environment.assign_group(c, "eat")
                    wb -= 1
                else:
                    environment.assign_group(c, "farm")
            return

        warriors_rest = [c for c in rest if c.role == "Warrior"]
        farmers_rest = [c for c in rest if c.role == "Farmer"]

        # --- Spawn warriors aggressively ---
        # Need 2 villagers + 12 wheat. Use warriors as fodder first.
        spawn_used = set()
        if wb >= 12 and total_warriors < 8 and step <= 16:
            # Pick 2 to spawn. Prefer low-priority villagers.
            pool = []
            # Hungry warriors (s_s_m=3) are bad candidates (they need to eat)
            # Use s_s_m<=2 warriors first as fodder, then farmers
            fodder = [c for c in warriors_rest if c.steps_since_meal <= 2]
            fodder += [c for c in farmers_rest if c.steps_since_meal <= 2]
            if len(fodder) >= 2:
                c1, c2 = fodder[0], fodder[1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                wb -= 12
                spawn_used = {id(c1), id(c2)}

        warriors_rest = [c for c in warriors_rest if id(c) not in spawn_used]
        farmers_rest = [c for c in farmers_rest if id(c) not in spawn_used]

        # --- Send warriors to cave ---
        # Strategy: send ANY warrior that isn't about to starve.
        # Each warrior with s_s_m <= 3 arriving cave at s_s_m+1 gets at least 1-3 attack steps.
        # Target: always fill cave as much as possible.
        for w in warriors_rest:
            if w.steps_since_meal >= 3:
                # Risky: arrive cave s_s_m=4, must leave next step = 1 attack only
                # Still better than farming (3 dmg > 2 wheat). Eat instead to reset.
                if wb >= 1:
                    environment.assign_group(w, "eat")
                    wb -= 1
                else:
                    environment.assign_group(w, "farm")
            else:
                environment.assign_group(w, "cave")

        # --- Farmers: farm to produce wheat ---
        for f in farmers_rest:
            if f.steps_since_meal >= 3 and wb >= 1:
                environment.assign_group(f, "eat")
                wb -= 1
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        # In cave: attack unless eating is imminent.
        # s_s_m >= 4 means next step they hit 5; if they move they arrive village at 5/6.
        # Safest: leave at s_s_m=4 (arrive village s_s_m=5, eat, safe).
        # At s_s_m=5 in cave: must leave now or starve next step.
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```