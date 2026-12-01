

Looking at the failures, the Dragon isn't being killed within 30 steps. My previous strategy was too conservative with food management, didn't build enough warriors, and likely had gaps in attack coverage (allowing Dragon regeneration).

Key issues to fix:
1. **Too many warriors sent back to eat** - leaving gaps where Dragon regenerates 5 HP/step
2. **Not building enough warriors before attacking** - need continuous attack coverage
3. **Eating priority too aggressive in village** - wastes productive turns
4. **Not aggressive enough** - need to commit warriors to sustained attack

New strategy:
- **Buildup phase (steps 0-7)**: Farm aggressively, spawn warriors with available resources. Keep 1-2 farmers farming to maintain wheat.
- **Attack phase (step 8+)**: Send warriors to cave in staggered waves ensuring continuous attack. Warriors attack until steps_since_meal = 5 (accept 1 HP loss on travel), then return, eat, and go back.
- **Critical**: Never allow a step without at least one attack to prevent 5 HP regeneration.
- In cave: attack aggressively, only retreat at steps_since_meal >= 5.
- In village: only eat at steps_since_meal >= 5, otherwise farm/spawn/send to cave.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Count warriors currently in cave and attacking
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # Separate by role
        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        # Priority: eat when at steps_since_meal >= 5 (last safe step)
        eat_warriors = [w for w in warriors if w.steps_since_meal >= 5]
        eat_farmers = [f for f in farmers if f.steps_since_meal >= 5]

        for w in eat_warriors:
            environment.assign_group(w, "eat")
        for f in eat_farmers:
            environment.assign_group(f, "eat")

        remaining_warriors = [w for w in warriors if w.steps_since_meal < 5]
        remaining_farmers = [f for f in farmers if f.steps_since_meal < 5]

        # Determine how many warriors we want in cave for continuous attack
        # Each warrior can attack ~4-5 steps before needing to eat
        # Cycle: 4 attacks + 1 travel out + 1 eat + 1 travel in = 7 steps
        # Need ceil(dragon_damage_needed / per_warrior_damage) effective attackers
        # Need at least 3-4 effective attackers for net positive damage

        if step < 7:
            # BUILDUP PHASE: Spawn warriors aggressively
            # Keep 1-2 farmers farming
            farming_farmers = remaining_farmers[:2]
            spare_farmers = remaining_farmers[2:]

            # Spawn warriors using spare farmers or warriors
            spawnable = spare_farmers + remaining_warriors
            while len(spawnable) >= 2 and wheat >= 12:
                environment.assign_group(spawnable[0], "spawn warrior")
                environment.assign_group(spawnable[1], "spawn warrior")
                wheat -= 12
                spawnable = spawnable[2:]

            for f in farming_farmers:
                environment.assign_group(f, "farm")

            # Remaining warriors farm (produce 2 wheat each)
            for w in remaining_warriors:
                environment.assign_group(w, "farm")

            # Extra farmers also farm
            for f in spare_farmers:
                environment.assign_group(f, "farm")

        else:
            # ATTACK PHASE
            # Send warriors to cave to maintain attack coverage
            # Target: have 3-4 warriors in cave attacking at any time
            target_in_cave = min(6, max(4, warriors_in_cave + 2))
            need_to_send = max(0, target_in_cave - warriors_in_cave)

            # Send warriors to cave
            send_to_cave = remaining_warriors[:need_to_send]
            for w in send_to_cave:
                environment.assign_group(w, "cave")

            remaining_warriors = remaining_warriors[need_to_send:]

            # If dragon is nearly dead, send ALL warriors
            if dragon_hp <= 15:
                for w in remaining_warriors:
                    environment.assign_group(w, "cave")
                remaining_warriors = []

            # Remaining warriors: spawn if possible, else farm
            if wheat >= 12 and len(remaining_warriors) >= 2:
                environment.assign_group(remaining_warriors[0], "spawn warrior")
                environment.assign_group(remaining_warriors[1], "spawn warrior")
                remaining_warriors = remaining_warriors[2:]

            for w in remaining_warriors:
                environment.assign_group(w, "farm")

            # Farmers: farm to produce wheat
            # If dragon is nearly dead, send extra farmers to cave
            if dragon_hp <= 10 and len(remaining_farmers) > 2:
                for f in remaining_farmers[2:]:
                    environment.assign_group(f, "cave")
                remaining_farmers = remaining_farmers[:2]

            for f in remaining_farmers:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Check how many are in cave and their status
        # We want to keep attacking continuously

        for c in components:
            # If steps_since_meal >= 5, must go back (will arrive at 6, eat immediately)
            # At 5 they can still attack this step, travel next step
            # But to avoid starving: assign village when steps_since_meal >= 5
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            # If very low HP and dragon isn't about to die, retreat
            elif c.hp <= 1 and dragon_hp > 10:
                environment.assign_group(c, "village")
            else:
                # Attack! This is the main goal.
                environment.assign_group(c, "attack")
```