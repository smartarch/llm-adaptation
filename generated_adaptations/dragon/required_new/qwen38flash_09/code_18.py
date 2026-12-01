from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat_remaining = environment.farm.wheat
        num_warriors = len(environment.warriors)
        num_farmers = len(environment.farmers)

        assigned = {}

        # --- PASS 1: Villagers who MUST eat (ssm >= 5, about to starve) ---
        for c in components:
            if c.steps_since_meal >= 5:
                if wheat_remaining >= 1:
                    assigned[id(c)] = "eat"
                    wheat_remaining -= 1
                else:
                    assigned[id(c)] = "farm"  # no choice

        # --- PASS 2: Spawn warriors aggressively (need ~3 for fast kill) ---
        target_warriors = 3 if dragon_hp > 20 else 0
        # Count how many will need to eat soon (ssm >= 3)
        upcoming_eaters = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 3:
                upcoming_eaters += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 3:
                upcoming_eaters += 1
        reserve = upcoming_eaters + 2

        if dragon_hp > 20 and num_warriors < target_warriors:
            # Find available farmers (healthy, not hungry) for spawning pairs
            avail_farmers = []
            for c in components:
                if id(c) not in assigned and c.role == "Farmer" and c.steps_since_meal <= 2:
                    avail_farmers.append(c)
            while len(avail_farmers) >= 2 and num_warriors < target_warriors and dragon_hp > 20:
                if wheat_remaining >= 12 + reserve:
                    assigned[id(avail_farmers[0])] = "spawn warrior"
                    assigned[id(avail_farmers[1])] = "spawn warrior"
                    wheat_remaining -= 12
                    num_warriors += 1
                    avail_farmers = avail_farmers[2:]
                else:
                    break

        # --- PASS 3: Send warriors to cave (early = fresh = best timing) ---
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= 3 and c.steps_since_meal <= 1:
                assigned[id(c)] = "cave"

        # --- PASS 4: Endgame all-in: send everyone healthy to cave ---
        if dragon_hp <= 15:
            for c in components:
                if id(c) in assigned:
                    continue
                if c.hp >= 2 and c.steps_since_meal <= 4:
                    assigned[id(c)] = "cave"
        if dragon_hp <= 5:
            for c in components:
                if id(c) in assigned:
                    continue
                if c.hp >= 1 and c.steps_since_meal <= 5:
                    assigned[id(c)] = "cave"

        # --- PASS 5: Remaining farmers eat if getting hungry (ssm >= 4) ---
        for c in components:
            if id(c) in assigned:
                continue
            if c.steps_since_meal >= 4:
                if wheat_remaining >= 1:
                    assigned[id(c)] = "eat"
                    wheat_remaining -= 1
                else:
                    assigned[id(c)] = "farm"

        # --- PASS 6: Everything else farms ---
        for c in components:
            if id(c) not in assigned:
                assigned[id(c)] = "farm"

        # Execute all assignments
        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for c in components:
            # ssm >= 5: leave cave now, arrive village ssm=6, eat (take 1 HP hit)
            # ssm >= 6: already starving, must leave
            # Also leave if critically low HP and dragon not about to die
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            elif c.hp <= 2 and dragon_hp > 15:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")