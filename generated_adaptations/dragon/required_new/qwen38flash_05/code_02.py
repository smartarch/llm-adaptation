import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._wave_counter = 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        farm = environment.farm
        wheat = farm.wheat
        dragon = environment.dragon

        # Categorize by eating urgency
        need_eat = []
        can_act = []
        for c in components:
            if c.steps_since_meal >= 4:
                need_eat.append(c)
            else:
                can_act.append(c)

        # Priority 1: Feed those about to starve
        for c in need_eat:
            environment.assign_group(c, "eat")

        # Separate by role
        warriors_avail = [c for c in can_act if c.role == "Warrior"]
        farmers_avail = [c for c in can_act if c.role == "Farmer"]

        # Count warriors already in cave for rotation awareness
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Priority 2: Send warriors to cave (staggered for continuous DPS)
        # Send at most ceil(len/2) warriors per step to create natural rotation
        num_to_send = max(1, math.ceil(len(warriors_avail) / 2)) if warriors_avail else 0
        # If dragon HP is low, send all
        if dragon.hp <= 25:
            num_to_send = len(warriors_avail)

        for c in warriors_avail[:num_to_send]:
            environment.assign_group(c, "cave")
        warriors_staying = warriors_avail[num_to_send:]

        # Priority 3: Spawning warriors
        # Use pairs of villagers (prefer staying warriors + farmers) for spawn warrior
        num_eaters = len(need_eat)
        spawn_pool = list(warriors_staying) + list(farmers_avail)
        spawned = 0
        while len(spawn_pool) >= 2 and wheat >= 12 + num_eaters:
            # Check sustainability: remaining farmers should produce enough wheat
            remaining_farm_count = len(spawn_pool) - 2 + len([x for x in spawn_pool if x.role == "Farmer"])
            # Keep at least 1-2 farmers farming
            remaining_farming = sum(1 for x in spawn_pool[2:] if x.role == "Farmer")
            if remaining_farming >= 1 or wheat >= 25:
                environment.assign_group(spawn_pool[0], "spawn warrior")
                environment.assign_group(spawn_pool[1], "spawn warrior")
                spawned += 1
                spawn_pool = spawn_pool[2:]
            else:
                break

        # Remaining spawn_pool members go back to their roles
        remaining_warriors = [c for c in spawn_pool if c.role == "Warrior"]
        remaining_farmers = [c for c in spawn_pool if c.role == "Farmer"]

        # Send remaining warriors to cave if dragon is low HP
        if dragon.hp <= 20:
            for c in remaining_warriors:
                environment.assign_group(c, "cave")
            remaining_warriors = []

        # Warriors staying (not spawning): send to cave if enough total in cave, else farm
        for c in remaining_warriors:
            if warriors_in_cave + num_to_send >= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Priority 4: Farmers farm for wheat production
        # If dragon very low, sacrifice some farmers to attack
        emergency_cave = 0
        if dragon.hp <= 10 and len(remaining_farmers) > 2:
            emergency_cave = len(remaining_farmers) - 2

        for i, c in enumerate(remaining_farmers):
            if i < emergency_cave:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon = environment.dragon

        # Separate by eating urgency
        must_return = []
        can_fight = []

        for c in components:
            if c.steps_since_meal >= 4:
                must_return.append(c)
            else:
                can_fight.append(c)

        # Priority 1: Those nearing starvation must return to village
        for c in must_return:
            environment.assign_group(c, "village")

        # Priority 2: Everyone else attacks the dragon
        for c in can_fight:
            environment.assign_group(c, "attack")