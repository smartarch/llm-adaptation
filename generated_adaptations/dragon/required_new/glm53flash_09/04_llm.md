Looking at the failures: the dragon's 5 HP/step regeneration (whenever nobody attacks) and the 30-step limit mean we need sustained, high damage — so we must build up warriors quickly and keep a rotation of attackers in the cave so regeneration never kicks in. I also tightened the food schedule: villagers eat at `steps_since_meal >= 4`, and cave villagers head home at `>= 4`, so they arrive in the village at 5 and eat before starving at 6, while still getting 3 attack steps per trip.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Rough estimate of damage potential of fighters currently in the cave
        attackers_in_cave = sum(
            1 for v in environment.warriors + environment.farmers
            if v.location == "Cave" and v.steps_since_meal < 4
        )
        # Endgame: if the dragon is nearly dead or time is running out,
        # send everyone available into the cave.
        endgame = dragon_hp <= 3 * max(attackers_in_cave, 1) or step >= 24

        assigned = set()
        for c in components:
            # Eat before starvation (starving starts at 6 consecutive steps)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                continue

            if endgame:
                environment.assign_group(c, "cave")
                assigned.add(id(c))
                continue

            if c.role == "Warrior":
                if c.hp >= 2:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                assigned.add(id(c))

        # Farmers: keep a core of 2 farming for food, convert surplus into
        # warriors when wheat allows (12 wheat per spawned warrior).
        farmers = [c for c in components
                   if c.role == "Farmer" and id(c) not in assigned]
        keep = min(2, len(farmers))
        spare = farmers[keep:]

        # Need wheat for the spawn plus a food buffer.
        affordable_pairs = max(0, (wheat - 20) // 12)
        i = 0
        while i + 1 < len(spare) and affordable_pairs > 0:
            environment.assign_group(spare[i], "spawn warrior")
            environment.assign_group(spare[i + 1], "spawn warrior")
            assigned.add(id(spare[i]))
            assigned.add(id(spare[i + 1]))
            affordable_pairs -= 1
            i += 2

        for c in farmers:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Travel home in time to eat before starving (starves at 6).
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```