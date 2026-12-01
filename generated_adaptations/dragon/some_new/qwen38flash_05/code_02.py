import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        farm = environment.farm
        wheat = farm.wheat
        warriors = environment.warriors
        farmers = environment.farmers

        warriors_in_cave = sum(1 for w in warriors if w.location == "Cave")
        all_villagers = len(warriors) + len(farmers)

        assigned_ids = set()

        # Priority 1: EAT - anyone with steps_since_meal >= 4 MUST eat now
        # (at 4, going to cave would make it 5, then next step 6 = starve)
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned_ids.add(id(c))

        # Priority 2: SPAWN warriors aggressively in early game
        # Need 2 villagers in spawn group + 12 wheat per spawn
        available = [c for c in components if id(c) not in assigned_ids]
        if wheat >= 12 and len(available) >= 2 and step < 16:
            num_spawns = min(len(available) // 2, 2)
            for i in range(num_spawns):
                c1 = available[i * 2]
                c2 = available[i * 2 + 1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                assigned_ids.add(id(c1))
                assigned_ids.add(id(c2))

        # Priority 3: Send well-fed warriors to cave
        # Only send warriors with steps_since_meal <= 2 (will be 3 after moving, safe)
        available = [c for c in components if id(c) not in assigned_ids]
        warriors_to_send = [c for c in available if c.role == "Warrior" and c.hp >= 3]
        # Sort by steps_since_meal (send fresher ones first)
        warriors_to_send.sort(key=lambda c: c.steps_since_meal)

        # Target: maintain about 5 warriors in cave at any time
        target_in_cave = 5
        needed = max(0, target_in_cave - warriors_in_cave)

        # Also consider: if dragon HP is low, send more
        if environment.dragon.hp <= 30:
            needed = len(warriors_to_send)  # Send everyone available

        for c in warriors_to_send[:needed]:
            environment.assign_group(c, "cave")
            assigned_ids.add(id(c))

        # Priority 4: Farmers farm (they produce 5 wheat/step)
        available = [c for c in components if id(c) not in assigned_ids]
        for c in available:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
                assigned_ids.add(id(c))

        # Priority 5: Remaining warriors - eat if moderately hungry, else go to cave
        available = [c for c in components if id(c) not in assigned_ids]
        for c in available:
            if c.role == "Warrior" and c.steps_since_meal <= 2 and c.hp >= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "eat")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon = environment.dragon

        for c in components:
            # Must leave to eat: at steps_since_meal=4, going to village makes it 5 (safe).
            # At steps_since_meal=5, going to village makes it 6 (lose 1HP but can eat next step).
            # At 3: attack makes it 4 (safe). So threshold is >= 4 to leave.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Low HP warriors/farmers should retreat (dragon hits for 1 damage 40% of time)
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Farmers in cave deal only 1 damage - send them back to farm
            elif c.role == "Farmer":
                environment.assign_group(c, "village")
            # Healthy warriors attack
            else:
                environment.assign_group(c, "attack")