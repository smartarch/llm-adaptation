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

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        farmers_in_cave = sum(1 for f in environment.farmers if f.location == "Cave")

        # Separate into those who MUST eat vs available
        must_eat = [c for c in components if c.steps_since_meal >= 4]
        available = [c for c in components if c.steps_since_meal < 4]

        for c in must_eat:
            environment.assign_group(c, "eat")

        if not available:
            return

        warriors_avail = [c for c in available if c.role == "Warrior"]
        farmers_avail = [c for c in available if c.role == "Farmer"]

        # ENDGAME: dump everything at the dragon
        if dragon_hp <= 20:
            for w in warriors_avail:
                environment.assign_group(w, "cave")
            for f in farmers_avail:
                if wheat >= 1 and f.steps_since_meal < 3:
                    environment.assign_group(f, "cave")
                elif f.steps_since_meal < 3:
                    environment.assign_group(f, "farm")
                else:
                    environment.assign_group(f, "eat")
            return

        # Try to spawn a warrior every step if possible
        spawned = False
        if wheat >= 12 and step < 18:
            # Prefer using farmers for spawning (they're less valuable in cave)
            if len(farmers_avail) >= 2:
                environment.assign_group(farmers_avail[0], "spawn warrior")
                environment.assign_group(farmers_avail[1], "spawn warrior")
                farmers_avail = farmers_avail[2:]
                spawned = True
            elif len(farmers_avail) >= 1 and len(warriors_avail) >= 1 and warriors_in_cave >= 1:
                environment.assign_group(farmers_avail[0], "spawn warrior")
                environment.assign_group(warriors_avail[0], "spawn warrior")
                farmers_avail = farmers_avail[1:]
                warriors_avail = warriors_avail[1:]
                spawned = True

        # Send warriors to cave ASAP
        # After step 2, send warriors. Early on keep some for spawning.
        send_threshold = 3 if warriors_in_cave < 2 else 0
        if step >= 2 or warriors_in_cave >= 1:
            for w in warriors_avail:
                if step >= send_threshold or warriors_in_cave >= 2:
                    environment.assign_group(w, "cave")
                    warriors_avail = []
                    break
            # If we still have warriors, send them all after step 4
            if step >= 4:
                for w in warriors_avail:
                    environment.assign_group(w, "cave")
                warriors_avail = []

        # Remaining warriors: spawn if possible, else farm
        if not spawned and wheat >= 12 and len(warriors_avail) >= 2 and step < 15:
            environment.assign_group(warriors_avail[0], "spawn warrior")
            environment.assign_group(warriors_avail[1], "spawn warrior")
            warriors_avail = warriors_avail[2:]

        for w in warriors_avail:
            environment.assign_group(w, "farm")

        # Farmers farm to produce wheat
        for f in farmers_avail:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # MUST leave cave at steps_since_meal >= 4 to eat in time
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Retreat if very low HP (but not in endgame)
            elif c.hp <= 1 and dragon_hp > 15:
                environment.assign_group(c, "village")
            else:
                # Always attack - prevent dragon regen!
                environment.assign_group(c, "attack")