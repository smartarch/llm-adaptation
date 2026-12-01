

Looking at the failures, the main issue is that the Dragon isn't being killed in time. The key insight I'm missing is that I need to:

1. Attack **every single step** after the first attack (to prevent regen)
2. Be much more aggressive with warrior spawning and deployment
3. Warriors should go to cave with ssm ≤ 1 to guarantee 3 full attack cycles
4. In cave, warriors MUST attack unless ssm ≥ 5 (not 4, to get more attacks)

Let me redesign with a tighter rotation: 4+ warriors staggered ~1 step apart, always maintaining at least 1-2 attackers.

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

        # Classify villagers
        must_eat = []
        warriors_for_cave = []
        warriors_farm = []
        farmers = []

        for c in components:
            if c.role == "Warrior":
                if c.steps_since_meal >= 3:
                    must_eat.append(c)
                else:
                    warriors_for_cave.append(c)
            else:  # Farmer
                if c.steps_since_meal >= 4:
                    must_eat.append(c)
                else:
                    farmers.append(c)

        # Assign eaters
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Track remaining components for spawning decisions
        # We'll use farmers for spawning if conditions are right
        remaining_farmers = list(farmers)
        remaining_warriors_for_cave = list(warriors_for_cave)

        meals = len(must_eat)
        wheat_after_meals = wheat - meals

        # Spawning priority:
        # 1. No warriors -> spawn warrior ASAP
        # 2. < 4 warriors -> spawn warrior
        # 3. < 5 villagers total -> spawn farmer
        spawned_this_step = False

        if total_warriors == 0 and len(remaining_farmers) >= 2 and wheat_after_meals >= 12:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
            wheat_after_meals -= 12
            spawned_this_step = True
        elif total_warriors < 4 and len(remaining_farmers) >= 2 and wheat_after_meals >= 12:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
            wheat_after_meals -= 12
            spawned_this_step = True
        elif total_villagers < 6 and len(remaining_farmers) >= 2 and wheat_after_meals >= 10:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn farmer")
            remaining_farmers = remaining_farmers[2:]
            wheat_after_meals -= 10
            spawned_this_step = True

        # Warriors: send to cave aggressively
        if not self._attack_began:
            # Begin attack once we have 3+ warriors in village ready
            ready_count = len(remaining_warriors_for_cave) + warriors_in_cave
            if ready_count >= 2 and len(remaining_warriors_for_cave) >= 1:
                # Send 2 warriors to start
                send_count = min(2, len(remaining_warriors_for_cave))
                for c in remaining_warriors_for_cave[:send_count]:
                    environment.assign_group(c, "cave")
                remaining_warriors_for_cave = remaining_warriors_for_cave[send_count:]
                self._attack_began = True
                # Rest stay to farm
                for c in remaining_warriors_for_cave:
                    environment.assign_group(c, "farm")
                remaining_warriors_for_cave = []
            else:
                for c in remaining_warriors_for_cave:
                    environment.assign_group(c, "farm")
                remaining_warriors_for_cave = []
        else:
            # Rotation: keep ~3 warriors in cave
            target = min(3, total_warriors)
            deficit = max(0, target - warriors_in_cave)
            send_count = min(deficit, len(remaining_warriors_for_cave))
            for i, c in enumerate(remaining_warriors_for_cave):
                if i < send_count:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            remaining_warriors_for_cave = []

        # Remaining farmers: farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

        # Safety: ensure all components assigned
        # (eat, spawn, cave, farm should cover all paths)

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
                # Attack unless absolutely must leave (ssm >= 5 means next step is 6 = starving)
                if c.steps_since_meal >= 5:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
            else:
                # Farmer in cave
                if c.steps_since_meal >= 5:
                    environment.assign_group(c, "village")
                else:
                    # Only attack if no warriors are attacking
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 5
                    )
                    if warriors_attacking == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
```