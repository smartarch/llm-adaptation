

Looking at the failures, the dragon is never killed. The core problem is that with synchronized warriors cycling together, there are large gaps where the dragon regenerates 5 HP/step. With only 2 warriors attacking in sync (3 attacks then 3 gap steps), the net damage is actually *negative* (9 damage vs 15 regen).

The key insight is **staggering warriors** so that attacks happen every step. I need to:
1. Limit how many warriors go to cave per step (send ~1-2 per step for natural staggering)
2. Spawn warriors very aggressively to reach 3-4 total quickly
3. If nobody is attacking at all, send everyone to prevent regen

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)

        # Count warriors currently able to attack in cave (ssm < 4 means they haven't been assigned to leave yet)
        cave_warriors = [w for w in environment.warriors if w.location == "Cave"]
        # Warriors in cave with ssm < 4 will be assigned to attack next step
        attackers_soon = len([w for w in cave_warriors if w.steps_since_meal < 4])

        # --- Priority 1: EAT (ssm >= 4 in village → eat to be safe) ---
        eat_comps = []
        remaining = []
        for comp in components:
            if comp.steps_since_meal >= 4:
                eat_comps.append(comp)
            else:
                remaining.append(comp)
        for c in eat_comps:
            environment.assign_group(c, "eat")
        if not remaining:
            return

        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        # --- Priority 2: Warriors go to cave ---
        # Only useful if they arrive in cave with ssm <= 3 (can attack before forced to leave)
        # ssm_village=0 → arrive ssm=1, attack steps 1,2,3 → 3 attacks
        # ssm_village=1 → arrive ssm=2, attack steps 2,3 → 2 attacks
        # ssm_village=2 → arrive ssm=3, attack step 3 → 1 attack
        # ssm_village=3 → arrive ssm=4, must leave → 0 attacks → skip, let them eat next step
        eligible = [w for w in warriors if w.steps_since_meal <= 2]
        not_eligible = [w for w in warriors if w.steps_since_meal >= 3]

        # How many to send? Stagger for continuous coverage.
        # If nobody attacking, send ALL eligible. Otherwise send up to 1-2 to stagger.
        if attackers_soon == 0:
            send_limit = len(eligible)  # emergency: send everyone
        else:
            send_limit = min(len(eligible), 2)  # stagger: max 2 per step

        num_send = min(send_limit, len(eligible))
        for i in range(num_send):
            environment.assign_group(eligible[i], "cave")
        for i in range(num_send, len(eligible)):
            # Excess warriors: farm to build up wheat
            environment.assign_group(eligible[i], "farm")
        for w in not_eligible:
            # ssm=3 warriors will eat next step (ssm=4). Let them farm this step or eat now.
            if w.steps_since_meal >= 3:
                environment.assign_group(w, "eat")
            else:
                environment.assign_group(w, "farm")

        # --- Priority 3: Farmer management — aggressive warrior spawning ---
        # Reserve wheat for meals (1 wheat per villager per ~6 steps, keep buffer)
        meal_reserve = total_villagers + 3  # buffer of 3 wheat
        available_wheat = max(0, wheat - meal_reserve)
        max_affordable = available_wheat // 12  # 12 wheat per warrior

        num_total_warriors = len(environment.warriors)
        keep_farming = 2  # minimum farmers to sustain food production

        available_farmers = max(0, len(farmers) - keep_farming)
        max_pairs = available_farmers // 2

        # Determine how many spawn pairs we want
        if num_total_warriors == 0 and attackers_soon == 0:
            # CRITICAL: no attackers at all, spawn as many as possible
            # Also use ALL farmers (even the farming ones) if desperate
            total_available = len(farmers) // 2
            desired = min(total_available, max_affordable)
        elif num_total_warriors <= 2 or attackers_soon < 2:
            # Need more attackers, spawn aggressively
            desired = min(max_pairs, max_affordable)
        elif total_villagers < 5:
            # Build up population
            desired = min(max_pairs, max_affordable)
        elif attackers_soon < 3:
            # Want 3-4 warriors for staggered continuous attack
            desired = min(max_pairs, max_affordable, 2)
        else:
            # Have enough attackers, spawn if affordable
            desired = min(max_pairs, max_affordable, 1)

        # Always try to spawn if < 5 villagers and 2+ farmers are free (optional constraint)
        if total_villagers < 5 and len(farmers) >= 2 and wheat >= 12:
            desired = max(desired, min(len(farmers) // 2, max_affordable))

        # If no warriors and we can spawn at least 1 pair, always do it
        if num_total_warriors <= 1 and len(farmers) >= 2 and available_wheat >= 12:
            desired = max(desired, 1)

        assigned = 0
        for i in range(desired * 2):
            if i < len(farmers):
                environment.assign_group(farmers[i], "spawn warrior")
                assigned += 1

        for i in range(assigned, len(farmers)):
            environment.assign_group(farmers[i], "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for comp in components:
            if comp.steps_since_meal >= 4:
                # Must go to village NOW to eat in time
                environment.assign_group(comp, "village")
            elif dragon_hp > 0:
                environment.assign_group(comp, "attack")
            else:
                environment.assign_group(comp, "cave")
```