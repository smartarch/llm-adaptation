

Looking at the analysis, the core issues are:
1. Dragon not dying in time - need more aggressive warrior spawning and deployment
2. Need to spawn at least one farmer (economy hint)
3. The rotation and timing of attacks is crucial

Key insight: Dragon regens 5 HP/step ONLY if nobody attacks. Even 1 attack prevents regen. So start attacking ASAP with any warriors, then keep adding more. Net damage with N attackers = 3N - 5 per step when all attack simultaneously. Need at least 2 consistent attackers minimum, ideally 4+.

Strategy: Aggressively spawn warriors every step, send them to cave at s_m<=2, stagger their deployment for continuous coverage, and spawn a farmer when population is low for wheat economy.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        n_warriors = len(all_warriors)
        n_farmers = len(all_farmers)
        n_total = n_warriors + n_farmers
        w_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # Sort by hunger priority (most urgent first)
        remaining = sorted(components, key=lambda c: -c.steps_since_meal)
        assigned = set()

        # === PRIORITY 1: EAT (s_m >= 4, must eat before s_m hits 5 and next step is 6) ===
        for c in remaining:
            if c.steps_since_meal >= 4 and wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                wheat -= 1

        remaining = [c for c in remaining if id(c) not in assigned]
        if not remaining:
            return

        # === PRIORITY 2: SPAWN AGGRESSIVELY ===
        # Reserve just enough for meals next step (1 per villager who hasn't eaten recently)
        # But be less conservative - allow spending most wheat on spawns
        spawn_pool = [c for c in remaining if id(c) not in assigned]
        spawn_ids = set()

        # How much wheat do we truly need reserved?
        # Only villagers with s_m >= 3 will need to eat next step
        need_to_eat_next = sum(1 for c in environment.warriors + environment.farmers
                              if c.steps_since_meal >= 3 and c.location == "Village")
        reserve = need_to_eat_next
        spare = max(0, wheat - reserve)

        # Spawn warrior if we have < 8 warriors (we need many for sustained attack)
        if spare >= 12 and len(spawn_pool) >= 2:
            # Use up to 2 pairs for warrior spawn
            num_w_spawns = min(spare // 12, len(spawn_pool) // 2, 2)
            for i in range(num_w_spawns * 2):
                environment.assign_group(spawn_pool[i], "spawn warrior")
                spawn_ids.add(id(spawn_pool[i]))
                wheat -= 12
                spare -= 12

            # If population < 5 and we still have wheat, spawn a farmer too
            if n_total < 5 and spare >= 10 and len(spawn_pool) > num_w_spawns * 2 + 1:
                for i in range(num_w_spawns * 2, min(num_w_spawns * 2 + 2, len(spawn_pool))):
                    environment.assign_group(spawn_pool[i], "spawn farmer")
                    spawn_ids.add(id(spawn_pool[i]))
                    wheat -= 10
                    spare -= 10
        elif n_total < 5 and spare >= 10 and len(spawn_pool) >= 2:
            # No warrior spawn possible but spawn farmer for economy
            for i in range(2):
                environment.assign_group(spawn_pool[i], "spawn farmer")
                spawn_ids.add(id(spawn_pool[i]))
                wheat -= 10

        remaining = [c for c in remaining if id(c) not in spawn_ids]
        if not remaining:
            return

        warriors_rem = [c for c in remaining if c.role == "Warrior"]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]

        # === PRIORITY 3: SEND WARRIORS TO CAVE ===
        # Be aggressive - send at s_m <= 2 always (3 attack window from s_m=1 to s_m=3)
        # Even at s_m=2, we get 1-2 attacks which prevents regen
        for c in warriors_rem:
            if dragon_hp > 0 and c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # === PRIORITY 4: FARMERS FARM ===
        # Farmers help kill only if dragon is nearly dead
        for c in farmers_rem:
            if dragon_hp > 0 and dragon_hp <= 2 and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        for c in components:
            if c.steps_since_meal >= 4:
                # MUST leave now: arrive village at s_m=5, eat at s_m=5
                # At s_m=5 in cave, moving → arrive s_m=6 = dead
                environment.assign_group(c, "village")
            elif dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```