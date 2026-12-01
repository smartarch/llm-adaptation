

Looking at the test failures, I need to:
1. **Spawn more aggressively**: The optional constraint expects that when `wheat >= total_villagers + cost` and < 5 villagers and 2+ free farmers, spawning should happen. My `meal_reserve` was too high (added +3 buffer).
2. **Send all eligible warriors to cave**: Don't artificially limit how many go to cave. We need many attackers to beat the dragon's regen.
3. **Be more aggressive about warrior spawning**: especially when warrior count is low.

The dragon has 100 HP with 5/step regen when nobody attacks. I need sustained 2+ attackers per step. With 30-step limit and eating cycles, I need ~3-4 warriors cycling. The strategy: send every warrior that can possibly attack, spawn warriors as fast as wheat allows.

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

        # Count warriors that can attack in cave soon (will be assigned to attack this step)
        cave_warriors = [w for w in environment.warriors if w.location == "Cave"]
        # Warriors in cave with ssm < 4 will attack (not sent to village)
        attackers_next_step = len([w for w in cave_warriors if w.steps_since_meal < 4])

        # Priority 1: Anyone who must eat (ssm >= 4) eats immediately
        eat_set = set()
        for comp in components:
            if comp.steps_since_meal >= 4:
                environment.assign_group(comp, "eat")
                eat_set.add(id(comp))

        warriors_here = [c for c in components if c.role == "Warrior" and id(c) not in eat_set]
        farmers_here = [c for c in components if c.role == "Farmer" and id(c) not in eat_set]

        if dragon_hp <= 0:
            for c in warriors_here + farmers_here:
                environment.assign_group(c, "farm")
            return

        # Priority 2: Send warriors to cave if they can deliver at least 1 attack
        # Warrior at village ssm=0 → arrives cave ssm=1 → attacks at ssm=1,2,3 → 3 attacks
        # ssm=1 → arrives ssm=2 → attacks ssm=2,3 → 2 attacks
        # ssm=2 → arrives ssm=3 → attacks ssm=3 → 1 attack
        # ssm=3 → arrives ssm=4 → must leave → 0 attacks (skip)
        sendable = [w for w in warriors_here if w.steps_since_meal <= 2]
        stay = [w for w in warriors_here if w.steps_since_meal >= 3]

        # Send ALL sendable warriors to cave - we want max attack pressure
        # The dragon regen punishes gaps heavily
        for w in sendable:
            environment.assign_group(w, "cave")

        # Stay warriors (ssm=3): eat now to be ready next cycle, OR farm
        # Eat at ssm=3 so they're ready quickly (they could also go to cave but arrive at ssm=4 useless)
        for w in stay:
            if w.steps_since_meal >= 3:
                environment.assign_group(w, "eat")
            else:
                environment.assign_group(w, "farm")

        # Priority 3: Farmer management — aggressive warrior spawning
        # Per optional constraint hint: reserve = 1 wheat per villager
        reserve = total_villagers  # one meal per villager as reserve

        # Compute available wheat for spawning
        wheat_for_spawn = max(0, wheat - reserve)
        max_warrior_affordable = wheat_for_spawn // 12
        max_farmer_affordable = wheat_for_spawn // 10

        # How many farmers do we need to keep farming for food production?
        # Each farmer = 5 wheat/step. Each villager consumes 1 wheat/6 steps.
        # Net wheat from 1 farmer with V villagers = 5 - V/6
        # For V=10: 5 - 10/6 = 3.33 > 0, so 1 farmer can sustain 10 villagers
        # So 1 farmer is plenty for food. Use rest for spawning.
        num_farmers = len(farmers_here)

        # Target warrior count for sustained attack coverage.
        # Each warrior can attack ~3 steps out of every ~7 cycle steps.
        # For 2-3 simultaneous attackers every step: need ~4-5 warriors total.
        # But we only have 30 steps. Aim for 3-4 warriors.

        # Decision for spawn count:
        # Use ALL farmers for spawning warriors if we have many warriors needed.
        # Always keep at least 0 farmers farming IF we have lots of wheat,
        # but keep at least 1 farmer if we don't have enough to immediately spawn.

        # Determine desired spawn pairs
        desired_pairs = 0

        # Always spawn warriors when possible (high priority)
        max_possible_pairs = num_farmers // 2

        # Keep at least 1 farmer farming to sustain food production long-term
        # unless we can afford immediate spawns to cover food gap
        min_farmers_to_farm = 1

        available_for_spawn = max(0, num_farmers - min_farmers_to_farm)
        max_pairs = available_for_spawn // 2

        # If we urgently need attackers (few warriors or no attackers next step)
        if attackers_next_step == 0 and total_warriors == 0:
            # Critical: NO warriors exist! Spawn as many as possible.
            # Use all farmers for spawning
            max_pairs = num_farmers // 2
            desired_pairs = min(max_pairs, max_warrior_affordable)
        elif attackers_next_step == 0 and total_warriors <= 1:
            # Very urgent
            max_pairs = num_farmers // 2
            desired_pairs = min(max_pairs, max_warrior_affordable)
        elif total_warriors < 4 or attackers_next_step < 2:
            # Build up warriors
            desired_pairs = min(max_pairs, max_warrior_affordable)
        else:
            # Have enough warriors, spawn if affordable (optional constraint: < 5 villagers)
            if total_villagers < 5 and num_farmers >= 2 and max_warrior_affordable >= 1:
                desired_pairs = min(max_pairs, max_warrior_affordable)
            else:
                desired_pairs = min(max_pairs, max_warrior_affordable, 1)

        # Always at least 1 pair if < 5 villagers, 2 farmers available, and affordable
        if total_villagers < 5 and num_farmers >= 2 and wheat >= reserve + 12:
            desired_pairs = max(desired_pairs, 1)

        desired_pairs = min(desired_pairs, num_farmers // 2)
        desired_pairs = min(desired_pairs, max_warrior_affordable)

        for i in range(desired_pairs * 2):
            environment.assign_group(farmers_here[i], "spawn warrior")

        for i in range(desired_pairs * 2, num_farmers):
            environment.assign_group(farmers_here[i], "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for comp in components:
            if comp.steps_since_meal >= 4:
                # Must leave cave to eat in time
                environment.assign_group(comp, "village")
            elif dragon_hp > 0:
                environment.assign_group(comp, "attack")
            else:
                environment.assign_group(comp, "cave")
```