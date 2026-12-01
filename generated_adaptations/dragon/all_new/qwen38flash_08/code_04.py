from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_villagers = len(all_warriors) + len(all_farmers)
        total_warriors = len(all_warriors)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")
        warriors_in_village = total_warriors - warriors_in_cave

        # Check if attack phase should be active (have warriors and dragon alive)
        attack_phase = (total_warriors > 0 and dragon_hp > 0)

        # Sort all components by hunger urgency (most hungry first)
        hungry_first = sorted(components, key=lambda c: -c.steps_since_meal)

        # === PHASE 1: EAT (highest priority) ===
        eat_ids = set()
        available_wheat = wheat
        for c in hungry_first:
            if c.steps_since_meal >= 4 and available_wheat > 0:
                environment.assign_group(c, "eat")
                eat_ids.add(id(c))
                available_wheat -= 1

        remaining = [c for c in components if id(c) not in eat_ids]

        if not remaining:
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # === PHASE 2: SPAWN (build population aggressively) ===
        # Rules: if < 5 villagers and wheat allows, spawn.
        # If no warriors, prioritize warrior spawn.
        spawn_used = set()
        remaining_for_spawn = warriors_rem + farmers_rem

        # Determine what to spawn: warriors if none/low, farmers to build economy
        num_spawn_warriors = 0
        num_spawn_farmers = 0

        # Reserve wheat for eating (1 per villager roughly)
        reserve = total_villagers
        usable_wheat = max(0, available_wheat - reserve)

        if total_warriors == 0:
            # No warriors at all - MUST spawn a warrior urgently
            # Need 2 villagers + 12 wheat
            if len(remaining_for_spawn) >= 2 and usable_wheat >= 12:
                num_spawn_warriors = 1
        elif total_warriors < 6 and step < 8:
            # Build warrior force early
            if len(remaining_for_spawn) >= 2 and usable_wheat >= 12:
                # Can spawn up to 2 warriors
                max_warrior_spawns = min(len(remaining_for_spawn) // 2, usable_wheat // 12, 2)
                num_spawn_warriors = max_warrior_spawns
                # Also try to spawn a farmer if population < 5
                leftover_villagers = len(remaining_for_spawn) - num_spawn_warriors * 2
                leftover_wheat = usable_wheat - num_spawn_warriors * 12
                if total_villagers < 5 and leftover_villagers >= 2 and leftover_wheat >= 10:
                    num_spawn_farmers = 1
        elif total_villagers < 5:
            # Few villagers - spawn farmers for economy
            if len(remaining_for_spawn) >= 2 and usable_wheat >= 10:
                num_spawn_farmers = min(len(remaining_for_spawn) // 2, usable_wheat // 10, 1)

        total_spawn_villagers = num_spawn_warriors * 2 + num_spawn_farmers * 2
        if total_spawn_villagers > 0:
            spawn_candidates = remaining_for_spawn[:total_spawn_villagers]
            # Assign warriors to spawn first, then farmers
            idx = 0
            for _ in range(num_spawn_warriors * 2):
                if idx < len(spawn_candidates):
                    environment.assign_group(spawn_candidates[idx], "spawn warrior")
                    spawn_used.add(id(spawn_candidates[idx]))
                    idx += 1
            for _ in range(num_spawn_farmers * 2):
                if idx < len(spawn_candidates):
                    environment.assign_group(spawn_candidates[idx], "spawn farmer")
                    spawn_used.add(id(spawn_candidates[idx]))
                    idx += 1

        # Update remaining lists after spawning
        warriors_rem = [c for c in warriors_rem if id(c) not in spawn_used]
        farmers_rem = [c for c in farmers_rem if id(c) not in spawn_used]

        # === PHASE 3: SEND WARRIORS TO CAVE ===
        # Warriors should go to cave ASAP to maintain continuous attack
        for c in warriors_rem:
            if c.steps_since_meal < 4:
                # Safe to go to cave (will arrive with s_m=+1, can attack ~3-4 more steps)
                environment.assign_group(c, "cave")
            else:
                # Too hungry, stay and farm (will eat next opportunity)
                environment.assign_group(c, "farm")

        # === PHASE 4: FARMERS FARM (or go to cave if dragon nearly dead) ===
        if dragon_hp <= 3 and dragon_hp > 0:
            # Dragon is about to die, send everyone
            for c in farmers_rem:
                if c.steps_since_meal < 4:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
        else:
            for c in farmers_rem:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            # Must leave if about to starve (s_m >= 5 means 1 step before starvation)
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            # If dragon is alive, attack
            elif dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                # Dragon dead, go home
                environment.assign_group(c, "village")