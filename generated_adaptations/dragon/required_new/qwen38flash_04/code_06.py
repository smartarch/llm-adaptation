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

        # Count forces in cave
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # Priority 1: MUST eat at steps_since_meal >= 5 (would starve next step)
        # Priority 2: EAT at steps_since_meal >= 4 (to reset cycle, avoid cave danger)
        eat_list = []
        safe_list = []
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
            else:
                safe_list.append(c)

        for c in eat_list:
            environment.assign_group(c, "eat")

        if not safe_list:
            return

        safe_warriors = [c for c in safe_list if c.role == "Warrior"]
        safe_farmers = [c for c in safe_list if c.role == "Farmer"]

        # Decide how many warriors to keep in cave / send to cave
        # Target: at least 2 warriors attacking at all times for 6 dmg/step
        # If dragon nearly dead, dump everything
        if dragon_hp <= 12:
            target_in_cave = warriors_in_cave + len(safe_warriors) + len(safe_farmers)
        elif step < 6:
            # Buildup phase: get warriors in cave ASAP, spawn more
            target_in_cave = warriors_in_cave + len(safe_warriors)
        else:
            target_in_cave = max(2, warriors_in_cave + 1)

        need_send = max(0, target_in_cave - warriors_in_cave)
        send_to_cave = safe_warriors[:need_send]
        for w in send_to_cave:
            environment.assign_group(w, "cave")

        remaining_warriors = safe_warriors[need_send:]

        # Spawn warriors aggressively during early/mid game
        if wheat >= 12 and step < 22 and len(remaining_warriors) >= 2:
            environment.assign_group(remaining_warriors[0], "spawn warrior")
            environment.assign_group(remaining_warriors[1], "spawn warrior")
            remaining_warriors = remaining_warriors[2:]
        elif wheat >= 12 and step < 22 and len(remaining_warriors) >= 1 and len(safe_farmers) >= 1:
            environment.assign_group(remaining_warriors[0], "spawn warrior")
            environment.assign_group(safe_farmers[0], "spawn warrior")
            remaining_warriors = remaining_warriors[1:]
            safe_farmers = safe_farmers[1:]

        # Remaining warriors farm
        for w in remaining_warriors:
            environment.assign_group(w, "farm")

        # Farmers: farm to produce wheat
        # Only send farmers to cave if dragon is about to die and we need bodies
        if dragon_hp <= 10 and len(safe_farmers) > 2:
            for f in safe_farmers[2:]:
                environment.assign_group(f, "cave")
            safe_farmers = safe_farmers[:2]

        for f in safe_farmers:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # MUST leave cave at steps_since_meal >= 4:
            #   Travel takes 1 step → arrives in village at steps=5 → eats step 6.
            #   If we wait until steps=5: arrives at steps=6 → STARVING before eating.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Retreat if very damaged (but not if dragon is about to die)
            elif c.hp <= 1 and dragon_hp > 8:
                environment.assign_group(c, "village")
            else:
                # Always attack to prevent dragon regeneration
                environment.assign_group(c, "attack")