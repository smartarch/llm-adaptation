**Analysis:** Seed=3 likely collapses because spawning too aggressively drains wheat, then everyone starves and the army evaporates. Fix: spawn at most **one pair per step** (instead of an unbounded loop), require a healthier wheat buffer, and add **phase-staggered deployment** — warriors only depart to the cave in a rotating schedule so the cave group stays small (fewer villagers exposed to the Dragon's 40% AoE and 20% eat chance per attack step), while continuity of attacks is maintained across steps. Warriors with low wheat stay home farming/eating instead of dying in the cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        total = n_farmers + n_warriors
        dragon_alive = environment.dragon.hp > 0
        dragon_hp = environment.dragon.hp
        reserve = total + 2

        assigned = set()

        # 1) Hungry villagers must eat
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        unassigned = [c for c in components if id(c) not in assigned]

        # 2) Spawning: at most one pair per step, with a healthy buffer
        if dragon_alive:
            if (n_warriors < 4 and wheat >= reserve + 12 + 6
                    and len(unassigned) >= 2):
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12
                unassigned = [c for c in components if id(c) not in assigned]
            elif (n_farmers < 2 and wheat >= reserve + 10 + 6
                    and len(unassigned) >= 2):
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))
                wheat -= 10
                unassigned = [c for c in components if id(c) not in assigned]

        # 3) Assignments
        farmers_home = 0
        for c in unassigned:
            if c.role == "Farmer":
                if farmers_home < 2 or not dragon_alive:
                    environment.assign_group(c, "farm")
                    farmers_home += 1
                elif dragon_hp <= 15:
                    environment.assign_group(c, "cave")
                elif n_warriors == 0:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                    farmers_home += 1
            else:
                # Staggered deployment: 3 of every 5 phase slots depart.
                # Keeps the cave group small (less dragon retaliation)
                # while someone attacks nearly every step.
                if wheat >= reserve and (id(c) + step) % 5 < 3:
                    environment.assign_group(c, "cave")
                    wheat -= 1
                else:
                    environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```