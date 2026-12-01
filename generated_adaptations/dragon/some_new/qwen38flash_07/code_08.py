from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        total_w = len(environment.warriors)
        total_f = len(environment.farmers)

        # --- Classify villagers ---
        must_eat = []
        warriors_sc0 = []
        warriors_sc1 = []
        warriors_sc2 = []
        warriors_sc3 = []
        farmers_sc0 = []
        farmers_sc1 = []
        farmers_sc2 = []
        farmers_sc3 = []

        for c in components:
            sc = c.steps_since_meal
            if c.role == "Warrior":
                if sc >= 4:
                    must_eat.append(c)
                elif sc == 0:
                    warriors_sc0.append(c)
                elif sc == 1:
                    warriors_sc1.append(c)
                elif sc == 2:
                    warriors_sc2.append(c)
                else:
                    warriors_sc3.append(c)
            else:
                if sc >= 4:
                    must_eat.append(c)
                elif sc == 0:
                    farmers_sc0.append(c)
                elif sc == 1:
                    farmers_sc1.append(c)
                elif sc == 2:
                    farmers_sc2.append(c)
                else:
                    farmers_sc3.append(c)

        # --- PRIORITY 1: Must eat (sc >= 4) ---
        for c in must_eat:
            environment.assign_group(c, "eat")

        # --- Gather all available farmers for farming/spawning ---
        all_farmers = farmers_sc0 + farmers_sc1 + farmers_sc2 + farmers_sc3
        all_warriors_avail = warriors_sc0 + warriors_sc1 + warriors_sc2 + warriors_sc3

        # --- PRIORITY 2: Spawn warriors aggressively ---
        spawn_w_list = []
        # Conditions: need warriors, have >=2 farmers, can afford
        need_warriors = (total_w < 7) or (warriors_in_cave == 0 and total_w < 5)
        reserve_needed = max(total_villagers, 6)  # 1 wheat food reserve per villager
        can_afford = wheat >= 12 + reserve_needed
        have_2_farmers = len(all_farmers) >= 4  # keep at least 2 for farming

        if need_warriors and can_afford and have_2_farmers:
            # Use up to (len(all_farmers) - 2) farmers in pairs for spawning
            surplus = len(all_farmers) - 2
            num_pairs = surplus // 2
            # Also limited by wheat
            num_pairs = min(num_pairs, int((wheat - reserve_needed) // 12))
            num_pairs = max(0, num_pairs)

            for i in range(num_pairs * 2):
                spawn_w_list.append(all_farmers.pop(0))

        # --- PRIORITY 3: Send warriors to cave (staggered) ---
        # Target: keep 3-5 warriors attacking at all times
        target_in_cave = min(max(3, total_w - 1), 5)
        deficit = max(0, target_in_cave - warriors_in_cave)
        # Also ensure at least 1 attacker if we have warriors
        if warriors_in_cave == 0 and all_warriors_avail:
            deficit = max(deficit, 2)

        cave_w_list = []
        # Send sc=0 warriors first (best cycle), then sc=1, then sc=2
        for c in warriors_sc0:
            if len(cave_w_list) >= deficit:
                break
            cave_w_list.append(c)
        for c in warriors_sc1:
            if len(cave_w_list) >= deficit:
                break
            cave_w_list.append(c)
        for c in warriors_sc2:
            if len(cave_w_list) >= deficit:
                break
            cave_w_list.append(c)
        # sc=3 warriors: don't send (they'll need to go back almost immediately)

        # Remove sent warriors from available pool
        all_warriors_avail = [c for c in all_warriors_avail if c not in cave_w_list]

        # --- PRIORITY 4: Remaining warriors farm (2 wheat) ---
        for c in all_warriors_avail:
            environment.assign_group(c, "farm")

        # --- PRIORITY 5: Farmers farm ---
        for c in all_farmers:
            environment.assign_group(c, "farm")

        # --- PRIORITY 6: Spawn warriors ---
        for c in spawn_w_list:
            environment.assign_group(c, "spawn warrior")

        # --- Assign cave warriors ---
        for c in cave_w_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # sc >= 4: MUST go village (travel takes 1 step, will arrive sc=5, eat next step)
        # sc <= 3: Attack (maximize damage, prevent dragon regen)
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")