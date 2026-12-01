The strategy keeps farmers in the Village to sustain food production, sends healthy warriors to attack, and rotates Cave villagers back before they risk missing a meal. It spends only surplus wheat on Warrior spawns, prioritizes the most overdue villagers for meals, and explicitly assigns every component on each call. As the Dragon gets close to death, it stops spawning and mobilizes Village farmers for a finishing push.

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp
        assigned = set()

        # Feed the villagers closest to the starvation limit first.
        due = sorted(
            (c for c in components if c.steps_since_meal >= 4),
            key=lambda c: c.steps_since_meal,
            reverse=True,
        )
        meal_budget = int(math.floor(wheat))
        for c in due[:meal_budget]:
            environment.assign_group(c, "eat")
            assigned.add(id(c))

        remaining_wheat = wheat - min(len(due), meal_budget)

        # Spawn Warriors only when food is available beyond a modest reserve.
        # Stop investing in new recruits once the Dragon is nearly defeated.
        available = [c for c in components if id(c) not in assigned]
        reserve = min(6, max(2, len(components) // 2))
        can_spawn = (
            dragon_hp > 30
            and remaining_wheat >= 12 + reserve
            and len(available) >= 2
        )

        if can_spawn:
            # Use Farmers as spawn-group workers where possible; keep Warriors
            # available to travel to the Cave.
            available.sort(key=lambda c: (c.role != "Farmer", c.hp))
            for c in available[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))

        # Assign every remaining villager explicitly.
        for c in components:
            if id(c) in assigned:
                continue

            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            elif dragon_hp <= 8 and wheat >= 2 * len(components):
                # A late-game push can be worth the temporary loss of farm output.
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp

        # Keep villagers' meal intervals safely below six steps. Returning at
        # four gives them time to travel to the Village and eat.
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```