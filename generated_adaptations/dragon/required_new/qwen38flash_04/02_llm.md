

Looking at this problem, I need to design a strategy that:
1. Builds up warrior forces early for maximum damage output
2. Maintains continuous attacks on the Dragon (preventing 5 HP/step regen)
3. Manages food/eating cycles (villagers must eat within 6 steps)
4. Handles the dangerous Dragon counterattacks (40% AoE damage, 20% instant kill)
5. Balances farming (wheat production) with attacking

**Strategy Design:**

**Phase 1 (Early, steps < 8):** Build up warriors and wheat. Farm with farmers, spawn warriors (2 warriors + 12 wheat per spawn). Keep everyone safe in the village.

**Phase 2 (Mid, steps 8-25):** Rotate warriors through the cave attacking the Dragon. Use a ~6-step cycle per warrior (travel, 3-4 attacks, travel, eat). Keep 2-3 farmers farming for wheat. Send warriors back to village when steps_since_meal ≥ 4 (accounting for 1-step travel).

**Phase 3 (Late, steps 25+ or Dragon HP low):** Throw all available warriors at the Dragon, sacrificing rotation safety to finish quickly.

**Food Management:** In village, eat when steps_since_meal ≥ 5. In cave, go back to village when steps_since_meal ≥ 4 (travel takes 1 step, arriving at 5 where they can eat).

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
        assigned = set()

        # Priority 1: MUST eat (steps_since_meal >= 5, next step would starve)
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                assigned.add(c)

        # Priority 2: Eat preemptively if steps_since_meal == 4 (safety margin)
        for c in components:
            if c not in assigned and c.steps_since_meal == 4:
                environment.assign_group(c, "eat")
                assigned.add(c)

        available = [c for c in components if c not in assigned]
        warriors_avail = [c for c in available if c.role == "Warrior"]
        farmers_avail = [c for c in available if c.role == "Farmer"]

        # Count current forces
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # Phase 1: Early game - build up warriors
        if step < 8:
            # Spawn warriors aggressively if possible
            if len(warriors_avail) >= 2 and wheat >= 12:
                # Use 2 warriors to spawn a new warrior
                environment.assign_group(warriors_avail[0], "spawn warrior")
                environment.assign_group(warriors_avail[1], "spawn warrior")
                assigned.add(warriors_avail[0])
                assigned.add(warriors_avail[1])
                warriors_avail = warriors_avail[2:]

            # Send to cave only if dragon is low HP
            if dragon_hp <= 20 and step >= 4:
                for w in warriors_avail:
                    if w.hp > 1:
                        environment.assign_group(w, "cave")
                        assigned.add(w)
                        warriors_avail.remove(w)

            # Everyone remaining farms
            for w in warriors_avail:
                if w not in assigned:
                    environment.assign_group(w, "farm")
                    assigned.add(w)

        # Phase 2: Attack phase
        else:
            # Keep 1 warrior in village for potential spawning/farming
            # If dragon is very low, send all
            if dragon_hp <= 10:
                warriors_to_send = warriors_avail
            elif len(warriors_avail) > 1:
                warriors_to_send = warriors_avail[:-1]
            else:
                warriors_to_send = warriors_avail

            for w in warriors_to_send:
                if w not in assigned and w.hp > 1:
                    environment.assign_group(w, "cave")
                    assigned.add(w)

            # Remaining warriors in village: farm or spawn
            remaining_warriors = [w for w in warriors_avail if w not in assigned]
            if wheat >= 12 and len(remaining_warriors) >= 2 and warriors_in_cave < 6:
                environment.assign_group(remaining_warriors[0], "spawn warrior")
                environment.assign_group(remaining_warriors[1], "spawn warrior")
                assigned.add(remaining_warriors[0])
                assigned.add(remaining_warriors[1])
                remaining_warriors = remaining_warriors[2:]

            for w in remaining_warriors:
                if w not in assigned:
                    environment.assign_group(w, "farm")
                    assigned.add(w)

        # Farmers: keep enough for wheat production
        # Need roughly 2-3 farmers farming for wheat supply
        min_farmers_farming = 3 if step < 12 else 2

        # Send extra farmers to cave if dragon is nearly dead
        if dragon_hp <= 15 and step >= 10:
            extra_farmers = farmers_avail[min_farmers_farming:]
            for f in extra_farmers:
                if f not in assigned and f.hp > 1:
                    environment.assign_group(f, "cave")
                    assigned.add(f)
            farmers_avail = farmers_avail[:min_farmers_farming]

        for f in farmers_avail:
            if f not in assigned:
                if wheat < 15 and step < 15:
                    environment.assign_group(f, "farm")
                else:
                    environment.assign_group(f, "farm")
                assigned.add(f)

        # Safety: any unassigned villagers
        for c in components:
            if c not in assigned:
                if c.steps_since_meal >= 3:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Must go back to eat (travel takes 1 step, arrive at steps+1)
            # If steps_since_meal >= 4: arrive at >= 5, can eat next step
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Too damaged, retreat
            elif c.hp <= 2:
                environment.assign_group(c, "village")
            # Dragon is almost dead - all-out attack (accept small risk)
            elif dragon_hp <= 10:
                environment.assign_group(c, "attack")
            # Normal: attack if safe to do so
            else:
                environment.assign_group(c, "attack")
```