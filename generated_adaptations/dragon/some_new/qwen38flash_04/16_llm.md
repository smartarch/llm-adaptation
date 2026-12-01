

Looking at the failures, the dragon isn't being killed because warriors are all synchronized (attack together, leave together), creating 3-step gaps where dragon regenerates 5 HP/step. With synchronized warriors: net damage per cycle = 3×3×num_warriors - 3×5 = 9N - 15. For N=2: net = 3/6 steps = 0.5/step. Way too slow.

The fix: **stagger warriors 3 steps apart** so there's always at least 1 attacker (no regen). With 3 warriors offset by 2-3 steps: continuous attack coverage, ~4.5 dmg/step, dragon dies in ~22 steps.

I'll track send timing with `self.last_send_step` and force warriors to eat early (ssm=2→0) to reset their ssm for perfect staggered sending.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.last_send_step = -3

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)

        cave_warriors = [w for w in environment.warriors if w.location == "Cave"]
        attackers_in_cave = len([w for w in cave_warriors if w.steps_since_meal < 4])

        # Decide if we want to send a warrior to cave this step
        want_send = (attackers_in_cave == 0) or (step - self.last_send_step >= 3)
        send_all = (attackers_in_cave == 0)  # emergency: send everyone

        # Separate components
        eat_mandatory = []  # ssm >= 4: must eat
        eat_queued = []     # ssm == 3: eat now to be ready to send next step
        candidates = []     # warriors eligible for cave (ssm <= 2)
        farmers = []
        warriors_other = []

        for comp in components:
            if comp.role == "Warrior":
                if comp.steps_since_meal >= 4:
                    eat_mandatory.append(comp)
                elif comp.steps_since_meal <= 2:
                    candidates.append(comp)
                else:  # ssm == 3
                    # If we want to send and no candidates available, eat to queue for next step
                    if want_send and not candidates:
                        eat_queued.append(comp)
                    else:
                        warriors_other.append(comp)
            else:
                if comp.steps_since_meal >= 4:
                    eat_mandatory.append(comp)
                else:
                    farmers.append(comp)

        # Pick who to send
        to_send = []
        if want_send and candidates:
            # Sort by ssm ascending (send freshest first)
            candidates.sort(key=lambda c: c.steps_since_meal)
            if send_all:
                to_send = candidates
            else:
                to_send = [candidates[0]]
                # Remaining candidates: farm this step
                for w in candidates[1:]:
                    warriors_other.append(w)
        elif want_send and eat_queued:
            # Eat the queued warrior this step, send next step
            pass  # eat_queued will eat, last_send_step not updated yet

        # Execute assignments
        for comp in eat_mandatory:
            environment.assign_group(comp, "eat")
        for comp in eat_queued:
            environment.assign_group(comp, "eat")
        for comp in to_send:
            environment.assign_group(comp, "cave")
        for comp in warriors_other:
            environment.assign_group(comp, "farm")

        if to_send:
            self.last_send_step = step

        # Farmer management: aggressive warrior spawning
        # Keep enough farmers for wheat production, spawn rest
        reserve = total_villagers  # 1 wheat per villager for meals
        available_wheat = max(0, wheat - reserve)
        max_warrior_spawns = available_wheat // 12

        num_farmers = len(farmers)
        # Keep at most 2 farmers for farming, use rest for spawning
        min_farm = min(2, num_farmers)
        available_for_spawn = max(0, num_farmers - min_farm)
        max_pairs = available_for_spawn // 2

        # Always try to spawn warriors when possible
        desired_pairs = min(max_pairs, max_warrior_spawns)

        # Be extra aggressive if few warriors exist
        total_warriors = len(environment.warriors)
        if total_warriors <= 2:
            # Can use all farmers for spawning if needed
            total_available = num_farmers // 2
            desired_pairs = max(desired_pairs, min(total_available, max_warrior_spawns))
            # But keep at least 1 farmer farming if possible
            if num_farmers > 2:
                desired_pairs = min(desired_pairs, (num_farmers - 1) // 2)
            else:
                desired_pairs = min(desired_pairs, num_farmers // 2)

        if total_villagers < 5 and num_farmers >= 2 and available_wheat >= 12:
            desired_pairs = max(desired_pairs, 1)

        desired_pairs = min(desired_pairs, num_farmers // 2)

        for i in range(desired_pairs * 2):
            environment.assign_group(farmers[i], "spawn warrior")
        for i in range(desired_pairs * 2, num_farmers):
            environment.assign_group(farmers[i], "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for comp in components:
            if comp.steps_since_meal >= 4:
                environment.assign_group(comp, "village")
            elif dragon_hp > 0:
                environment.assign_group(comp, "attack")
            else:
                environment.assign_group(comp, "cave")
```