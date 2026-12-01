

Looking at the test failures, the critical bug is clear: **villagers in the Cave with `steps_since_meal >= 4` are being assigned to "attack" instead of "village"**. Moving to the village takes 1 step, so a villager at ssm=4 must leave NOW to arrive at ssm=5 and eat at ssm=6 (the limit). My code used `>= 5` as the threshold, which is one step too late.

The fix: change the leave-cave threshold from `>= 5` to `>= 4` in `assign_in_cave`. Additionally, to ensure warriors always get at least 2 attacks per trip, they should only enter the cave with `ssm <= 2`, meaning warriors with `ssm >= 2` should eat first before heading to the cave.

For faster kills, I'll be more aggressive: start the attack as soon as 2 warriors are ready, and always try to maintain 3+ warriors in cave rotation.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._attack_began = False

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Phase 1: Classify all villagers
        eaters = []
        warriors_ready = []
        farmers_free = []

        for c in components:
            if c.role == "Warrior":
                # Warriors eat when ssm >= 2 to ensure they arrive at cave with ssm <= 2
                # and can attack for 2+ steps before needing to leave (ssm reaches 4)
                if c.steps_since_meal >= 2:
                    eaters.append(c)
                else:
                    warriors_ready.append(c)
            else:  # Farmer
                if c.steps_since_meal >= 4:
                    eaters.append(c)
                else:
                    farmers_free.append(c)

        # Phase 2: Assign eaters
        for c in eaters:
            environment.assign_group(c, "eat")

        meals = len(eaters)
        wheat_after_meals = wheat - meals

        # Phase 3: Spawning decisions using free farmers
        remaining_farmers = list(farmers_free)
        spawned = False

        # Priority: no warriors -> spawn warrior immediately
        if total_warriors == 0 and len(remaining_farmers) >= 2 and wheat_after_meals >= 12:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
            wheat_after_meals -= 12
            spawned = True
        # Build up warriors to 4+
        elif total_warriors < 4 and len(remaining_farmers) >= 2 and wheat_after_meals >= 12:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
            wheat_after_meals -= 12
            spawned = True
        # Grow population for food production
        elif total_villagers < 5 and len(remaining_farmers) >= 2 and wheat_after_meals >= 10:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn farmer")
            remaining_farmers = remaining_farmers[2:]
            wheat_after_meals -= 10
            spawned = True

        # Phase 4: Send warriors to cave
        if not self._attack_began:
            # Start attack as soon as we have 2 ready warriors
            if len(warriors_ready) >= 2:
                for c in warriors_ready:
                    environment.assign_group(c, "cave")
                warriors_ready = []
                self._attack_began = True
            else:
                for c in warriors_ready:
                    environment.assign_group(c, "farm")
                warriors_ready = []
        else:
            # Maintain rotation: target 3 warriors in cave
            target = min(3, total_warriors)
            deficit = max(0, target - warriors_in_cave)
            send_count = min(deficit, len(warriors_ready))
            for i, c in enumerate(warriors_ready):
                if i < send_count:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            warriors_ready = []

        # Phase 5: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "village")
            return

        for c in components:
            if c.role == "Warrior":
                # CRITICAL: Must leave at ssm >= 4 to arrive at village by ssm=5
                # and eat at ssm=6 (the starvation limit)
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
            else:  # Farmer
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    # Only attack if absolutely necessary (no warriors attacking)
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 4
                    )
                    if warriors_attacking == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
```