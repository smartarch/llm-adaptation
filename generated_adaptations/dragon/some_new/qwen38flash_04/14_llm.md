

Looking at the remaining 3 failures (seed=1, seed=3, no_initial_warriors), the core problem is **synchronization**: sending all warriors to cave simultaneously causes them to all attack together, then all leave together, creating gaps where the dragon regenerates 5 HP/step.

I need a **staggered pipeline** approach: send only 1 warrior to cave per step, creating natural offset in their attack windows. With 3+ warriors properly staggered, I can maintain 2-3 attackers every step (net +1 to +4 HP/step against dragon's regen).

Key changes:
1. **Send max 1 warrior per step** to cave (unless 0 attackers → emergency, send all)
2. **Village eat threshold: ssm >= 5** (not 4) to maximize farming/productivity  
3. **Aggressive spawning**: always spawn warriors if possible, especially < 5 villagers
4. **Cave: send back at ssm >= 4** (already correct)

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)
        total_warriors = len(environment.warriors)

        # How many warriors will be attacking next step?
        cave_warriors = [w for w in environment.warriors if w.location == "Cave"]
        attackers_next = len([w for w in cave_warriors if w.steps_since_meal < 4])

        # Priority 1: EAT (ssm >= 5 in village → must eat NOW, starving at 6)
        eat_comps = []
        remaining = []
        for comp in components:
            if comp.steps_since_meal >= 5:
                eat_comps.append(comp)
            else:
                remaining.append(comp)
        for c in eat_comps:
            environment.assign_group(c, "eat")
        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        if dragon_hp <= 0:
            for c in remaining:
                environment.assign_group(c, "farm")
            return

        # Priority 2: Warriors → cave (staggered: max 1 per step, unless 0 attackers)
        # Eligible: ssm <= 2 (arrive cave with ssm <= 3, can get 1-3 attacks before ssm=4)
        # ssm=0 → arrive ssm=1, attack ssm=1,2,3 → 3 attacks
        # ssm=1 → arrive ssm=2, attack ssm=2,3 → 2 attacks
        # ssm=2 → arrive ssm=3, attack ssm=3 → 1 attack
        # ssm=3 → arrive ssm=4, must leave → 0 attacks → not useful, eat instead
        eligible = [w for w in warriors_here if w.steps_since_meal <= 2]
        # Sort by ssm ascending (send freshest warriors first for max attacks)
        eligible.sort(key=lambda w: w.steps_since_meal)

        if attackers_next == 0:
            # No one attacking! Send all eligible to minimize regen damage
            num_send = len(eligible)
        else:
            # Stagger: send only 1 per step
            num_send = min(len(eligible), 1)

        for i in range(num_send):
            environment.assign_group(eligible[i], "cave")

        # Warriors not sent: if ssm >= 3, eat soon (arrive cave ssm=4 useless). 
        # If ssm <= 2 but not sent (stagger), farm this step.
        for i in range(num_send, len(eligible)):
            environment.assign_group(eligible[i], "farm")
        for w in warriors_here:
            if w.steps_since_meal >= 3:
                environment.assign_group(w, "farm")  # will eat next step at ssm>=4→5

        # Priority 3: Farmer management — aggressive warrior spawning
        # Reserve: 1 wheat per villager (for upcoming meals)
        reserve = total_villagers
        available_wheat = max(0, wheat - reserve)
        max_affordable = available_wheat // 12  # 12 per warrior spawn

        num_farmers = len(farmers_here)
        
        # Minimum farmers needed for food production (1 farmer = 5 wheat/step)
        # Each villager eats 1 wheat/6 steps. 1 farmer sustains 30 villagers.
        # So 1 farmer is plenty. Keep 2 farming for good margin, use rest for spawning.
        min_farmers = 2
        available_for_spawn = max(0, num_farmers - min_farmers)
        max_pairs = available_for_spawn // 2

        # Determine desired spawn pairs
        desired_pairs = 0

        if total_warriors == 0 and attackers_next == 0:
            # CRITICAL: no attackers possible. Spawn max, even use ALL farmers
            max_pairs = num_farmers // 2
            desired_pairs = min(max_pairs, max_affordable)
        elif total_warriors < 3 or attackers_next < 2:
            # Need more attackers
            desired_pairs = min(max_pairs, max_affordable)
        elif total_villagers < 5:
            # Building up
            desired_pairs = min(max_pairs, max_affordable)
        else:
            # Maintain warriors
            desired_pairs = min(max_pairs, max_affordable, 1)

        # Always spawn at least 1 pair if < 5 villagers and affordable
        if total_villagers < 5 and num_farmers >= 2 and available_wheat >= 12:
            desired_pairs = max(desired_pairs, 1)

        # If very few warriors (< 3), be aggressive
        if total_warriors < 3 and num_farmers >= 4:
            desired_pairs = max(desired_pairs, min((num_farmers - 2) // 2, max_affordable))

        desired_pairs = min(desired_pairs, num_farmers // 2)
        desired_pairs = min(desired_pairs, max_affordable)

        for i in range(desired_pairs * 2):
            environment.assign_group(farmers_here[i], "spawn warrior")

        for i in range(desired_pairs * 2, num_farmers):
            environment.assign_group(farmers_here[i], "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for comp in components:
            if comp.steps_since_meal >= 4:
                # Must go to village NOW: arrive at ssm=5, eat next step. Safe.
                environment.assign_group(comp, "village")
            elif dragon_hp > 0:
                environment.assign_group(comp, "attack")
            else:
                environment.assign_group(comp, "cave")
```