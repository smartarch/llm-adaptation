from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
import abc


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.spawned_farmer_ever = False

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_warr = len(all_warriors)
        total_villagers = total_warr + len(all_farmers)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # Categorize villagers
        eat_now = []          # since >= 4: must eat now
        eat_soon_warriors = [] # warriors since 2-3: eat to reset cycle
        ready_warriors = []    # warriors since 0-1: ready to send
        farmers = []

        for c in components:
            if c.steps_since_meal >= 4:
                eat_now.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 1:
                ready_warriors.append(c)
            elif c.role == "Warrior":
                eat_soon_warriors.append(c)
            else:
                farmers.append(c)

        # Priority 1: critical eaters
        for c in eat_now:
            environment.assign_group(c, "eat")

        # Priority 2: warriors eat to be ready soon
        for c in eat_soon_warriors:
            environment.assign_group(c, "eat")

        remaining_farmers = list(farmers)

        # Priority 3: Spawn warriors aggressively to maintain 4-6 for rotation
        spawned_this_step = False
        if total_warr < 5 and len(remaining_farmers) >= 2:
            reserve = max(total_villagers - 1, 1)
            if wheat >= 12 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]
                spawned_this_step = True

        # Priority 3b: Spawn farmer for economy (always try if we have spare farmers)
        # This satisfies optional constraint and builds wheat production
        if not spawned_this_step:
            # Spawn farmer when we have 3+ spare farmers (don't starve the farm)
            if len(remaining_farmers) >= 3:
                reserve = max(total_villagers, 1)
                if wheat >= 10 + reserve:
                    for c in remaining_farmers[:2]:
                        environment.assign_group(c, "spawn farmer")
                    remaining_farmers = remaining_farmers[2:]
                    self.spawned_farmer_ever = True
                    spawned_this_step = True
            # Also spawn farmer if few total villagers and we have any 2 spare
            elif total_villagers < 7 and len(remaining_farmers) >= 2:
                reserve = max(total_villagers, 1)
                if wheat >= 10 + reserve:
                    for c in remaining_farmers[:2]:
                        environment.assign_group(c, "spawn farmer")
                    remaining_farmers = remaining_farmers[2:]
                    self.spawned_farmer_ever = True

        # Priority 4: Send ready warriors to cave (stagger for continuous coverage)
        if ready_warriors:
            if warriors_in_cave == 0:
                # No attackers - emergency, send all ready
                to_send = len(ready_warriors)
            elif warriors_in_cave < 2:
                # Under-attacking - send up to 2
                to_send = min(len(ready_warriors), 2)
            else:
                # Good coverage - send 1 to stagger cycles
                to_send = min(len(ready_warriors), 1)

            for c in ready_warriors[:to_send]:
                environment.assign_group(c, "cave")
            # Remaining ready warriors: eat so they re-enter soon (avoids stalemate)
            for c in ready_warriors[to_send:]:
                environment.assign_group(c, "eat")

        # Priority 5: Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Must leave at since >= 4: travel arrives village at since=5, eat that step
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # Always attack. Even at low HP, the 3 damage is valuable;
                # dragon splash may kill us anyway, so attack is optimal.
                environment.assign_group(c, "attack")