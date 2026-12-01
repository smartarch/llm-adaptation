**Analysis:** The phase-staggered deployment was a mistake — it sent too few warriors, the Dragon regenerated between attacks, and win rate collapsed to 0%. Reverting to the aggressive approach (all warriors to the cave, continuous spawning) which achieved 67%, and for seed=3 the fix is: grow the population early (spawn farmers when total < 5, per the optional hint) so the economy can sustain the warrior stream, plus a fallback that keeps 2 farmers home while extra farmers assist the attack when no warriors exist.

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

        # 2) Spawning
        if dragon_alive:
            # Grow the economy early: small population -> spawn farmers
            if total < 5 and n_farmers >= 2 and wheat >= reserve + 10 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))
                wheat -= 10
                unassigned = [c for c in components if id(c) not in assigned]
            # Continuous warrior spawning while wheat allows
            while wheat >= reserve + 12 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12
                unassigned = [c for c in components if id(c) not in assigned]
            # Keep the farming base alive
            if n_farmers < 2 and wheat >= reserve + 10 and len(unassigned) >= 2:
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
                elif dragon_hp <= 15 or n_warriors == 0:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                    farmers_home += 1
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```