**Analysis:** The core problem is attack throughput: the Dragon has 100 HP and only net damage while at least someone attacks counts (it regenerates 5 HP otherwise). Each warrior can only attack ~2 steps per 5-step eat/travel cycle, and the Dragon kills villagers (20% eat chance per attack step), so we must **spawn warriors continuously** and keep a steady stream of fed warriors in the cave. New warriors spawn fed, so they can be sent straight to the cave. The strategy now:

- Eats anyone at `steps_since_meal >= 4`.
- Spends surplus wheat to **spawn warriors every step** (as long as wheat covers a meal reserve) — this both replaces losses and grows the attack force. Spawns a pair of farmers only if the farming base shrinks too much.
- Farmers always farm; warriors always head to the cave (they never idle in the village).
- In the cave, everyone attacks until `steps_since_meal >= 4` (damage is only lost at 6, so we maximize attack steps and still get home to eat before starving).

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
        reserve = total + 2  # one meal each + buffer

        assigned = set()

        # 1) Hungry villagers must eat
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                total -= 0  # eating consumes wheat handled by environment

        unassigned = [c for c in components if id(c) not in assigned]

        # 2) Continuous warrior spawning: keep the attack stream flowing
        if dragon_alive:
            # spawn warriors while wheat allows (12 per pair)
            while wheat >= reserve + 12 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12
                unassigned = [c for c in components if id(c) not in assigned]

            # keep the farming base alive: spawn farmers if too few
            if n_farmers < 2 and wheat >= reserve + 10 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))
                wheat -= 10
                unassigned = [c for c in components if id(c) not in assigned]

        # 3) Farmers farm, warriors go fight
        for c in unassigned:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Attack while still able; head home with enough margin to eat
            # (damage is lost only at 6 consecutive steps without food).
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```