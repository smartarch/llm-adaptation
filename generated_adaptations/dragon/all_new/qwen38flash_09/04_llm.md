

Looking at the failures, the main issues are:
1. **Dragon not killed** (0% win rate) - not enough sustained damage
2. **Farmers sent to cave** instead of staying to farm
3. **No warrior spawning** when warriors are dead/missing
4. **Warriors bouncing back/forth** without attacking enough
5. **Not enough spawning** early game

Key redesign:
- Warriors stay in cave and attack until they must leave to eat (sm≥4) or die
- Farmers stay in village to farm, never go to cave
- Aggressive warrior spawning when warriors are scarce
- Farmer spawning when villager count is low
- Track attack counts to satisfy the "2 attacks before leaving" constraint

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._cave_attack_count = {}  # id(c) -> attacks since entering cave

    def assign_in_village(self, components, environment, group_ids, step):
        total_wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        num_warriors = len(all_warriors)
        total_villagers = num_warriors + len(all_farmers)

        eat_list = []
        spawn_warrior_list = []
        spawn_farmer_list = []
        farm_list = []
        cave_list = []
        assigned_ids = set()

        # 1) Priority: villagers who must eat soon (sm >= 4 will hit 6 after travel)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                assigned_ids.add(id(c))

        remaining = [c for c in components if id(c) not in assigned_ids]
        farmers_in_village = [c for c in remaining if c.role == "Farmer"]
        warriors_in_village = [c for c in remaining if c.role == "Warrior"]

        # 2) Spawning logic
        # Need at least 1-2 farmers farming; use excess for spawning
        min_farm = max(1, min(2, len(farmers_in_village)))

        do_spawn_warrior = False
        do_spawn_farmer = False

        # Spawn warrior if warriors are scarce
        if num_warriors < 2 and total_wheat >= 12:
            do_spawn_warrior = True
        elif num_warriors < 4 and total_wheat >= 12 + total_villagers and step < 22:
            do_spawn_warrior = True

        # Spawn farmer if few total villagers
        if total_villagers < 5 and total_wheat >= 10 + total_villagers:
            do_spawn_farmer = True

        # Try to spawn (need 2+ spare farmers beyond minimum farming)
        spare_farmers = len(farmers_in_village) - min_farm

        if do_spawn_warrior and spare_farmers >= 2:
            sp = farmers_in_village[:2]
            spawn_warrior_list = sp
            for c in sp:
                assigned_ids.add(id(c))
            remaining = [c for c in remaining if id(c) not in assigned_ids]
            farmers_in_village = [c for c in remaining if c.role == "Farmer"]
        elif do_spawn_farmer and spare_farmers >= 2:
            sp = farmers_in_village[:2]
            spawn_farmer_list = sp
            for c in sp:
                assigned_ids.add(id(c))
            remaining = [c for c in remaining if id(c) not in assigned_ids]
            farmers_in_village = [c for c in remaining if c.role == "Farmer"]
        elif do_spawn_warrior and spare_farmers >= 2:
            sp = farmers_in_village[:2]
            spawn_warrior_list = sp
            for c in sp:
                assigned_ids.add(id(c))
            remaining = [c for c in remaining if id(c) not in assigned_ids]
            farmers_in_village = [c for c in remaining if c.role == "Farmer"]

        # 3) Warriors in village → send to cave if not close to starving
        for c in warriors_in_village:
            if id(c) not in assigned_ids:
                if c.steps_since_meal <= 3 and c.hp > 1:
                    cave_list.append(c)
                    self._cave_attack_count[id(c)] = 0
                    assigned_ids.add(id(c))
                else:
                    # Need to eat first
                    eat_list.append(c)
                    assigned_ids.add(id(c))

        # 4) Farm: all remaining farmers stay and farm (farmers don't go to cave)
        for c in farmers_in_village:
            if id(c) not in assigned_ids:
                farm_list.append(c)
                assigned_ids.add(id(c))

        # Safety: anything unassigned goes to farm
        for c in components:
            if id(c) not in assigned_ids:
                farm_list.append(c)
                assigned_ids.add(id(c))

        # Execute assignments
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior_list:
            environment.assign_group(c, "spawn warrior")
        for c in spawn_farmer_list:
            environment.assign_group(c, "spawn farmer")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        attack = []
        go_village = []
        assigned_ids = set()

        for c in components:
            cid = id(c)
            # Initialize tracking if new to cave
            if cid not in self._cave_attack_count:
                self._cave_attack_count[cid] = 0

            # Must leave to eat (travel will push sm to 5, eat next step)
            if c.steps_since_meal >= 4:
                go_village.append(c)
                assigned_ids.add(cid)
                self._cave_attack_count.pop(cid, None)
            # Too weak, will die soon
            elif c.hp <= 1:
                go_village.append(c)
                assigned_ids.add(cid)
                self._cave_attack_count.pop(cid, None)
            # Warriors attack (stay at least 2 attacks if possible)
            elif c.role == "Warrior":
                atk_count = self._cave_attack_count.get(cid, 0)
                # Always attack unless about to starve
                if c.steps_since_meal <= 3:
                    attack.append(c)
                    self._cave_attack_count[cid] = atk_count + 1
                    assigned_ids.add(cid)
                else:
                    go_village.append(c)
                    assigned_ids.add(cid)
                    self._cave_attack_count.pop(cid, None)
            # Farmers should not be in cave (only 1 dmg, weak HP)
            else:
                go_village.append(c)
                assigned_ids.add(cid)
                self._cave_attack_count.pop(cid, None)

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        # Safety: unassigned warriors attack
        for c in components:
            if id(c) not in assigned_ids:
                environment.assign_group(c, "attack")
```