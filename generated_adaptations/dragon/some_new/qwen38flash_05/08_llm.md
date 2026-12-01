

Looking at the test failures, I need to:
1. Build up warriors faster and more aggressively
2. Fix the eating/attack cycle for maximum DPS
3. Handle the optional constraint about spawning when < 5 villagers
4. Ensure the attack pipeline is tight enough to kill in 30 steps

The optimal warrior cycle is: eat(0) → cave(1) → atk(2) → atk(3) → atk(4) → atk(5) → village(6, -1HP) → eat(0) = 7 steps, 4 attacks. Warriors should eat at s_m≥3, and attack in cave while s_m≤4, leaving at s_m≥5.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        assigned = set()

        # Priority 1: Must eat - s_m >= 5 means next step hits 6 (starve)
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        # Priority 2: Warriors eat at s_m >= 3 for optimal 4-attack cycle
        for c in components:
            if id(c) not in assigned and c.role == "Warrior" and c.steps_since_meal >= 3:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        # Priority 3: Farmers eat at s_m >= 4
        for c in components:
            if id(c) not in assigned and c.role == "Farmer" and c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        # Priority 4: Spawn warriors aggressively in early game
        available = [c for c in components if id(c) not in assigned]
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)

        # Spawn warriors if we have < 8 warriors, 2+ available, and enough wheat
        # Keep reserve of ~1 meal per villager
        wheat_reserve = total_villagers + 2
        if (total_warriors < 8 and len(available) >= 2 and wheat >= 12 + wheat_reserve):
            num_spawn = min(len(available) // 2, 2)
            for i in range(num_spawn):
                c1 = available[i * 2]
                c2 = available[i * 2 + 1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                assigned.add(id(c1))
                assigned.add(id(c2))
                wheat -= 12

        # Priority 5: Spawn farmers if < 5 villagers (optional constraint)
        available = [c for c in components if id(c) not in assigned]
        if total_villagers < 5:
            farmers_avail = [c for c in available if c.role == "Farmer"]
            if len(farmers_avail) >= 2 and wheat >= 10 + wheat_reserve:
                environment.assign_group(farmers_avail[0], "spawn farmer")
                environment.assign_group(farmers_avail[1], "spawn farmer")
                assigned.add(id(farmers_avail[0]))
                assigned.add(id(farmers_avail[1]))
                wheat -= 10

        # Priority 6: Send warriors to cave (those with s_m <= 2, healthy)
        available = [c for c in components if id(c) not in assigned]
        warriors_to_send = sorted(
            [c for c in available if c.role == "Warrior" and c.hp >= 2 and c.steps_since_meal <= 2],
            key=lambda c: c.steps_since_meal
        )
        for c in warriors_to_send:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        # Priority 7: Farmers farm
        available = [c for c in components if id(c) not in assigned]
        for c in available:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
                assigned.add(id(c))

        # Priority 8: Remaining warriors - eat or go to cave
        available = [c for c in components if id(c) not in assigned]
        for c in available:
            if c.role == "Warrior":
                if c.steps_since_meal >= 3:
                    environment.assign_group(c, "eat")
                elif c.hp >= 2:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "eat")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Farmers in cave: send back to village (farming is 5x better)
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            # Must leave: s_m >= 5 means staying/attacking hits 6 (starve)
            elif c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            # Low HP: retreat
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Everyone else attacks
            else:
                environment.assign_group(c, "attack")
```