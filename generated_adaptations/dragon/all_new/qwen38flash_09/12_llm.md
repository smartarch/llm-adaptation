

The state tracking introduced bugs with stale entries. Let me simplify to a stateless approach that only uses observable attributes. The key insight: send warriors to cave only when sm ≤ 2 (guarantees 2+ attacks before needing to eat), and always have them attack while in cave unless critical.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_total = n_warriors + n_farmers

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # 1) Anyone at sm >= 4 must eat (will hit sm=6 after travel if not eating)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # 2) Spawn warrior aggressively - need warriors to deal damage
        # Always spawn if wheat allows and we have spare farmers
        if wheat >= 12 and len(farmers_rem) >= 3 and n_warriors < 4:
            spawn_warrior = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))

        # 3) Spawn farmer if total villagers low (for economy and future warriors)
        if not spawn_warrior and wheat >= 10 and len(farmers_rem) >= 3 and n_total < 5:
            spawn_farmer = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_farmer:
                done_ids.add(id(c))

        # 4) Send warriors to cave only when they have sm <= 2 (ensures 2+ attacks)
        for c in warriors_rem:
            if c.hp >= 2 and c.steps_since_meal <= 2:
                cave_list.append(c)
                done_ids.add(id(c))
            else:
                # sm=3 with hp ok -> eat now, will be fresh (sm=0) next cycle
                eat_list.append(c)
                done_ids.add(id(c))

        # 5) Remaining farmers always farm (never send farmers to cave)
        for c in farmers_rem:
            if id(c) not in done_ids:
                farm_list.append(c)
                done_ids.add(id(c))

        # Safety: any unassigned goes to farm
        for c in components:
            if id(c) not in done_ids:
                farm_list.append(c)

        # Execute assignments
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior:
            environment.assign_group(c, "spawn warrior")
        for c in spawn_farmer:
            environment.assign_group(c, "spawn farmer")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        attack = []
        go_village = []
        done_ids = set()

        for c in components:
            # Must return to eat before starving
            if c.steps_since_meal >= 4:
                go_village.append(c)
                done_ids.add(id(c))
            # Too weak - dragon counterattacks will kill them
            elif c.hp <= 1:
                go_village.append(c)
                done_ids.add(id(c))
            # Farmers shouldn't be in cave - send back
            elif c.role == "Farmer":
                go_village.append(c)
                done_ids.add(id(c))
            # Healthy warriors attack
            else:
                attack.append(c)
                done_ids.add(id(c))

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        # Safety: unassigned components attack
        for c in components:
            if id(c) not in done_ids:
                environment.assign_group(c, "attack")
```