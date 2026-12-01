**Analysis:** 67% win rate — big improvement. The seed=3 loss likely comes from a situation where all warriors died and the dragon started regenerating, or wheat dried up. Fixes:

1. **Fallback attackers:** if there are no warriors, send farmers to the cave too (1 damage each is still better than zero — it stops the Dragon's regeneration).
2. **Endgame rush:** when the Dragon is low on HP, send everyone (even farmers) to attack for the finishing blow.
3. **Guard against spawning with fewer than 2 free villagers** (spawn requires a pair), and prefer spawning warriors whenever the warrior count is low.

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
            # spawn warriors while wheat allows (12 per pair)
            while wheat >= reserve + 12 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12
                unassigned = [c for c in components if id(c) not in assigned]
            # keep the farming base alive
            if n_farmers < 2 and wheat >= reserve + 10 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))
                wheat -= 10
                unassigned = [c for c in components if id(c) not in assigned]

        # 3) Assignments
        for c in unassigned:
            if dragon_hp <= 15 and dragon_alive:
                # endgame rush: everyone attacks for the finishing blow
                environment.assign_group(c, "cave")
            elif c.role == "Farmer":
                # farmers fight only if there are no warriors at all
                if n_warriors == 0 and dragon_alive:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```