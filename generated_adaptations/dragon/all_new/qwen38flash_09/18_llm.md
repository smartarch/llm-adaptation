

Looking at the failures, I see two issues: (1) dragon not dying because spawning is blocked by overly conservative wheat reserves; (2) the previous logic with `wheat_committed` got tangled with `farm_list` items being modified. Let me simplify the strategy:

**Key design:**
- Reserve = `max(2, n_total/4)` wheat — covers upcoming meals realistically
- Spawn warrior whenever `wheat_after_eats - reserve >= 12`, capped at 6 warriors (need sustained DPS to overcome dragon regen of 5/step; net damage 3N-5 needs N≥4)
- Send warriors to cave only at sm ≤ 3, hp ≥ 2 (gives 1-2 safe attacks before needing to eat)
- Farmers NEVER go to cave (they die fast, deal 1 dmg)
- Cave warriors attack until sm=4 (must eat) or hp ≤ 1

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

        # Reserve wheat so we can always feed villagers (roughly 1/4 will eat each step in worst case)
        reserve = max(2, (n_total + 3) // 4)

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # 1) Must eat: sm >= 4 (would starve very soon)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # 2) Spawn decision: after eating + reserve, do we have enough?
        after_eat = wheat - len(eat_list)
        available_for_spawn = after_eat - reserve

        if n_warriors < 6 and available_for_spawn >= 12 and len(farmers_rem) >= 3:
            # Spawn warrior using 2 farmers; keep at least 1 farmer farming
            spawn_warrior = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))
        elif n_total < 6 and available_for_spawn >= 10 and len(farmers_rem) >= 3:
            # Spawn farmer to grow economy
            spawn_farmer = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_farmer:
                done_ids.add(id(c))

        # 3) Send healthy warriors to cave if they won't starve before returning
        # sm <= 3 -> travel (sm=4), attack (sm=4,5), return at sm=5, arrive village sm=6? 
        # Actually: send at sm<=3, attack 1-2 steps, must return at sm=4 to eat safely
        for c in warriors_rem:
            if c.hp >= 2 and c.steps_since_meal <= 3:
                cave_list.append(c)
                done_ids.add(id(c))
            elif c.hp <= 1:
                eat_list.append(c)
                done_ids.add(id(c))
            elif c.steps_since_meal == 3:
                # Too close to starvation; eat now for clean cycle
                eat_list.append(c)
                done_ids.add(id(c))
            else:
                # sm=4,5 should have been caught; sm>3 and hp>1 -> eat
                eat_list.append(c)
                done_ids.add(id(c))

        # 4) All remaining farmers farm (NEVER send farmers to cave)
        for c in farmers_rem:
            if id(c) not in done_ids:
                farm_list.append(c)
                done_ids.add(id(c))

        # Safety: anything unassigned goes to farm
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
            # Must return to eat before starving (sm=4 travel arrives sm=5, eat resets)
            if c.steps_since_meal >= 4:
                go_village.append(c)
                done_ids.add(id(c))
            # Too weak - dragon counterattack (1 dmg 40% chance) will likely kill
            elif c.hp <= 1:
                go_village.append(c)
                done_ids.add(id(c))
            # Farmers shouldn't be in cave - too fragile, low damage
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

        # Safety: any unassigned warrior attacks
        for c in components:
            if id(c) not in done_ids:
                environment.assign_group(c, "attack")
```