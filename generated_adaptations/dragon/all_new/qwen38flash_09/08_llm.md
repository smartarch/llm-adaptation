

Looking at the failures, the core problems are:

1. **Dragon never dies** - not enough sustained damage due to warrior deaths without replacement
2. **Warriors not spawned** when needed (too conservative thresholds, not enough farmers available)
3. **Farmers sometimes unavailable** for spawning because they're all farming/eating

Key fixes:
- **Much more aggressive spawning**: always try to spawn warrior when count < 4 and wheat allows
- **Priority spawning over farming** when warriors are scarce
- **Lower the warrior count threshold** for spawning
- **Ensure farmers NEVER go to cave** (they die fast and do little damage)
- **If no warriors exist at all**, use ANY available villagers for warrior spawning
- **Simpler rotation**: only send villagers to eat at sm >= 4; everyone else keeps working

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        n_warriors = len(all_warriors)
        n_total = n_warriors + len(all_farmers)

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # 1) Anyone at sm >= 4 must eat (they'll hit sm=6 by next step otherwise)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # 2) Aggressive warrior spawning
        # Need 2+ villagers available for spawning. Prefer using farmers.
        if len(farmers_rem) >= 2:
            if n_warriors == 0 and wheat >= 12:
                # Urgent: no warriors at all
                spawn_warrior = farmers_rem[:2]
                farmers_rem = farmers_rem[2:]
                for c in spawn_warrior:
                    done_ids.add(id(c))
            elif n_warriors < 4 and wheat >= 12:
                # Build up warrior army
                spawn_warrior = farmers_rem[:2]
                farmers_rem = farmers_rem[2:]
                for c in spawn_warrior:
                    done_ids.add(id(c))
            elif n_total < 5 and wheat >= 10:
                # Need more villagers overall
                spawn_farmer = farmers_rem[:2]
                farmers_rem = farmers_rem[2:]
                for c in spawn_farmer:
                    done_ids.add(id(c))

        # Also try with warriors as spawn material if desperate and no farmers left
        if not spawn_warrior and not spawn_farmer and n_warriors == 0 and len(warriors_rem) >= 2 and wheat >= 12:
            spawn_warrior = warriors_rem[:2]
            warriors_rem = warriors_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))

        # 3) Warriors in village -> send to cave if healthy
        for c in warriors_rem:
            if c.hp >= 2 and c.steps_since_meal <= 3:
                cave_list.append(c)
                done_ids.add(id(c))
            else:
                eat_list.append(c)
                done_ids.add(id(c))

        # 4) All remaining farmers stay and farm
        for c in farmers_rem:
            if id(c) not in done_ids:
                farm_list.append(c)
                done_ids.add(id(c))

        # Safety: any unassigned component defaults to farm (village safe)
        for c in components:
            if id(c) not in done_ids:
                farm_list.append(c)

        # Execute all assignments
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
            # Too weak, will die from dragon counterattack
            elif c.hp <= 1:
                go_village.append(c)
                done_ids.add(id(c))
            # Farmers should not be in cave - send back
            elif c.role == "Farmer":
                go_village.append(c)
                done_ids.add(id(c))
            # Healthy warriors attack the dragon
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