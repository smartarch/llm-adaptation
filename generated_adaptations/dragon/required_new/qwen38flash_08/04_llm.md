

Looking at the failures and the 67% win rate, I need to:

1. **Fix the "no_initial_warriors" case**: Must aggressively spawn warriors from farmers early
2. **Fix eating timing**: s_s_m >= 3 in cave (not 4) to safely return, since moving costs 1 step
3. **Be much more aggressive**: Ramp up warriors faster, attack harder earlier
4. **Better endgame push**: When Dragon is low, send everyone

The key insight is that Dragon regenerates 5 HP/step when unattacked - any gap is costly. I need continuous attack coverage with proper eating rotations.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_warriors = len(all_warriors)
        total_farmers = len(all_farmers)

        # Step 1: Handle urgent eaters (must eat now or starve next step)
        eaters = []
        remaining = []
        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
                environment.assign_group(c, "eat")
            else:
                remaining.append(c)

        farmers = [c for c in remaining if c.role == "Farmer"]
        warriors = [c for c in remaining if c.role == "Warrior"]

        # Endgame: Dragon nearly dead - everyone rushes
        if dragon_hp <= 15:
            for c in remaining:
                environment.assign_group(c, "cave")
            return

        # Aggressive spawning phase: build warriors ASAP
        # We want ~6 warriors for sustained damage
        spawn_warriors_used = set()

        if step <= 12 and total_warriors < 6 and wheat >= 12:
            # Spawn warriors using whoever is available (prioritize warriors as spawn fodder
            # since they produce less wheat, but use farmers if no warriors available)
            spawn_pool = warriors + farmers
            num_spawns = min(len(spawn_pool) // 2, 2)  # up to 2 spawns per step

            for i in range(num_spawns):
                idx1 = i * 2
                idx2 = i * 2 + 1
                if idx2 < len(spawn_pool):
                    environment.assign_group(spawn_pool[idx1], "spawn warrior")
                    environment.assign_group(spawn_pool[idx2], "spawn warrior")
                    spawn_warriors_used.add(id(spawn_pool[idx1]))
                    spawn_warriors_used.add(id(spawn_pool[idx2]))

        # Also consider spawning farmers early for wheat economy
        remaining2 = [c for c in remaining if id(c) not in spawn_warriors_used]
        farmers2 = [c for c in remaining2 if c.role == "Farmer"]
        warriors2 = [c for c in remaining2 if c.role == "Warrior"]

        if step <= 4 and total_farmers < 3 and wheat >= 10 and len(warriors2) >= 2:
            environment.assign_group(warriors2[0], "spawn farmer")
            environment.assign_group(warriors2[1], "spawn farmer")
            spawn_warriors_used.add(id(warriors2[0]))
            spawn_warriors_used.add(id(warriors2[1]))

        remaining3 = [c for c in remaining2 if id(c) not in spawn_warriors_used]
        farmers3 = [c for c in remaining3 if c.role == "Farmer"]
        warriors3 = [c for c in remaining3 if c.role == "Warrior"]

        # Determine how many warriors to send to cave
        # Goal: maintain 2-3 simultaneous attackers for continuous damage
        # With 6 warriors in rotation (3 attack, 1 move-to-cave, 1 move-to-village, 1 eat)
        # we get ~3 attackers at any time

        if total_warriors <= 1:
            send_to_cave = min(len(warriors3), 1)
        elif total_warriors <= 3:
            send_to_cave = min(len(warriors3), 2)
        elif total_warriors <= 5:
            send_to_cave = min(len(warriors3), 3)
        elif total_warriors <= 8:
            send_to_cave = min(len(warriors3), 3)
        else:
            send_to_cave = min(len(warriors3), 4)

        # Be more aggressive if dragon HP is getting lower
        if dragon_hp <= 50 and step >= 10:
            send_to_cave = min(len(warriors3), max(send_to_cave, 3))
        if dragon_hp <= 30 and step >= 15:
            send_to_cave = len(warriors3)  # all warriors to cave
        if step >= 24:
            send_to_cave = len(warriors3)  # desperate late game

        for i, c in enumerate(warriors3):
            if i < send_to_cave:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Farmers: mostly farm to sustain wheat production
        # Only send farmers to cave in desperate situations
        for c in farmers3:
            if wheat > 60 and dragon_hp <= 25:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for c in components:
            # Must leave to eat: at s_s_m=3, assign village → arrive with s_s_m=4, eat next step (s_s_m=5)
            # At s_s_m=4: assign village → arrive s_s_m=5 → must eat (s_s_m=6 = starving!)
            # So leave at s_s_m >= 3 to be safe
            if c.steps_since_meal >= 3:
                # If dragon is nearly dead, can take a risk and attack one more
                if dragon_hp <= 8:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```