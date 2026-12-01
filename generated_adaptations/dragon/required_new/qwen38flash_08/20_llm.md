

Looking at the issues more carefully:

1. **Synchronization problem**: All warriors go to cave at once, then all leave at once, creating gaps where dragon regens 5 HP/step. Need to stagger.
2. **Spawning not aggressive enough** for `no_initial_warriors`.
3. **Warriors with s_s_m=3 going to cave arrive at s_s_m=4 and immediately leave = 0 attacks wasted**.

My fix:
- Only send warriors to cave if s_s_m <= 2 (they get at least 1-3 attacks)
- Feed warriors at s_s_m = 3 to reset for a full 3-attack cycle
- Spawn very aggressively (up to 10 warriors) especially early
- The natural stagger from staggered spawn times creates offset waves
- In cave: attack if s_s_m <= 3, leave if >= 4 (no exceptions)

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        wb = wheat

        # Separate urgent eaters (s_s_m >= 4: MUST eat NOW)
        urgent = []
        rest = []
        for c in components:
            if c.steps_since_meal >= 4:
                urgent.append(c)
            else:
                rest.append(c)

        for c in urgent:
            if wb >= 1:
                environment.assign_group(c, "eat")
                wb -= 1
            else:
                environment.assign_group(c, "farm")

        if not rest:
            return

        warriors = [c for c in rest if c.role == "Warrior"]
        farmers = [c for c in rest if c.role == "Farmer"]
        total_w = len(environment.warriors)

        # Endgame: if dragon nearly dead, everyone rushes
        if dragon_hp <= 10:
            for c in rest:
                if c.steps_since_meal <= 2:
                    environment.assign_group(c, "cave")
                elif wb >= 1:
                    environment.assign_group(c, "eat")
                    wb -= 1
                else:
                    environment.assign_group(c, "farm")
            return

        # --- Spawn warriors aggressively ---
        # Use farmers as spawn fodder first (less valuable as attackers)
        spawned_ids = set()
        if wb >= 12 and total_w < 10 and step <= 18:
            fodder = [f for f in farmers if f.steps_since_meal <= 2]
            fodder += [w for w in warriors if w.steps_since_meal <= 1]
            if len(fodder) >= 2:
                environment.assign_group(fodder[0], "spawn warrior")
                environment.assign_group(fodder[1], "spawn warrior")
                wb -= 12
                spawned_ids = {id(fodder[0]), id(fodder[1])}
                warriors = [w for w in warriors if id(w) not in spawned_ids]
                farmers = [f for f in farmers if id(f) not in spawned_ids]

        # --- Feed warriors at s_s_m == 3 so they reset for full 3-attack cycle ---
        fed_ids = set()
        for w in warriors:
            if w.steps_since_meal >= 3:
                if wb >= 1:
                    environment.assign_group(w, "eat")
                    wb -= 1
                    fed_ids.add(id(w))
                else:
                    environment.assign_group(w, "farm")
        warriors_go = [w for w in warriors if id(w) not in fed_ids]

        # All warriors with s_s_m <= 2 go to cave
        for w in warriors_go:
            environment.assign_group(w, "cave")

        # --- Farmers: farm to sustain wheat economy ---
        for f in farmers:
            if f.steps_since_meal >= 3 and wb >= 1:
                environment.assign_group(f, "eat")
                wb -= 1
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        # s_s_m >= 4: must go to village to eat before starving
        # s_s_m <= 3: attack the dragon (prevents 5 HP regen)
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```