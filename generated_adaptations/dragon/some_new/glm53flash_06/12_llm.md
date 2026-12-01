**Analysis:** The `no_initial_warriors` case fails because when there are no warriors, *all* farmers rush to the cave, so nobody farms and no wheat is produced — spawning stops and everyone starves/dies. Fix: keep at least 2 farmers farming always, send only surplus farmers as fallback attackers, and make sure at least one pair is always free to spawn warriors when none exist. Also reduce risk in seed=3 by not committing everyone to the endgame rush if that would leave nobody eating (hungry villagers still get priority to eat).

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

        # 2) Spawning: always try to keep warriors coming
        if dragon_alive:
            while wheat >= reserve + 12 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12
                unassigned = [c for c in components if id(c) not in assigned]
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
                # keep at least 2 farmers farming to sustain wheat production
                if farmers_home < 2 or not dragon_alive:
                    environment.assign_group(c, "farm")
                    farmers_home += 1
                elif dragon_hp <= 15:
                    environment.assign_group(c, "cave")
                elif n_warriors == 0:
                    # fallback attackers while no warriors exist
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