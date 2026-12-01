

Looking at the failures, the main issues are:
1. Dragon is never killed - not enough sustained attack pressure due to warriors all cycling at the same time, and not spawning warriors aggressively enough
2. Warriors die from dragon attacks and aren't replaced

I need a strategy that:
- Spawns warriors aggressively (especially when few/no warriors exist, or < 5 villagers)
- Stagger warriors going to cave to maintain continuous attack coverage
- Never allow gaps where nobody attacks (dragon heals +5/step)
- Accept casualties and keep replacing warriors

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_villagers = environment.warriors + environment.farmers
        total_villagers = len(all_villagers)
        
        warriors_in_cave = [w for w in environment.warriors if w.location == "Cave"]
        warriors_attacking_now = [w for w in warriors_in_cave if w.steps_since_meal < 4]
        num_attacking = len(warriors_attacking_now)
        num_warriors_total = len(environment.warriors)
        
        # Separate eaters (highest priority)
        need_eat = []
        others = []
        for comp in components:
            if comp.steps_since_meal >= 4:
                need_eat.append(comp)
            else:
                others.append(comp)
        
        for comp in need_eat:
            environment.assign_group(comp, "eat")
        
        if not others:
            return
        
        warriors_here = [c for c in others if c.role == "Warrior"]
        farmers_here = [c for c in others if c.role == "Farmer"]
        
        # If dragon is dead, just farm
        if dragon_hp <= 0:
            for comp in others:
                environment.assign_group(comp, "farm")
            return
        
        # Decide how many warriors to send to cave this step
        # Target: maintain 2+ attackers continuously
        # Each warrior in cave can attack ~2 steps before leaving
        # So we need to replenish ~1 warrior per step into cave
        target_in_cave = max(2, min(3, num_warriors_total))
        warriors_should_go = max(0, target_in_cave - len(warriors_attacking_now))
        # Don't send more than we have
        num_to_send = min(len(warriors_here), warriors_should_go)
        
        # Also: if no one is attacking AND there are warriors in village, send them
        if num_attacking == 0 and num_to_send == 0 and len(warriors_here) > 0:
            num_to_send = len(warriors_here)
        
        # Send warriors to cave
        for i in range(num_to_send):
            environment.assign_group(warriors_here[i], "cave")
        
        # Extra warriors stay in village (farm to generate wheat)
        remaining_warriors = warriors_here[num_to_send:]
        
        # Aggressive warrior spawning - especially when few warriors
        # Priority 1: if no warriors attacking and no warriors heading to cave
        # Priority 2: if total villagers < 5
        # Priority 3: if we can afford it
        meal_reserve = total_villagers  # 1 wheat buffer per villager for next meal
        wheat_for_spawn = max(0, wheat - meal_reserve)
        max_affordable_warrior_spawns = wheat_for_spawn // 12
        
        # Determine how many spawn pairs we want
        spawn_priority = 0
        if num_warriors_total == 0 or (num_attacking == 0 and num_to_send == 0):
            spawn_priority = 3  # Critical: no one can attack
        elif total_villagers < 5:
            spawn_priority = 2  # Building up
        elif num_attacking < 2:
            spawn_priority = 1  # Need more attackers
        
        # Need 2 farmers per spawn. Keep at least 1 farmer for farming if possible.
        # But in critical priority, use all farmers for spawning
        min_farmers_for_farming = 1 if spawn_priority < 3 else 0
        available_for_spawn = max(0, len(farmers_here) - min_farmers_for_farming)
        max_possible_pairs = available_for_spawn // 2
        
        desired_pairs = 0
        if spawn_priority >= 2:
            # Spawn as many as we can afford
            desired_pairs = min(max_possible_pairs, max_affordable_warrior_spawns)
        elif spawn_priority == 1:
            # Spawn some
            desired_pairs = min(max_possible_pairs, max_affordable_warrior_spawns, 2)
        
        # If no warriors at all, be very aggressive
        if num_warriors_total <= 1 and len(farmers_here) >= 2 and wheat >= 12:
            desired_pairs = max(desired_pairs, min(len(farmers_here) // 2, wheat // 12))
        
        # Execute spawning
        spawn_farmers = farmers_here[:desired_pairs * 2]
        for comp in spawn_farmers:
            environment.assign_group(comp, "spawn warrior")
        
        # Remaining farmers farm
        remaining_farmers = farmers_here[desired_pairs * 2:]
        for comp in remaining_farmers:
            environment.assign_group(comp, "farm")
        
        # Warriors that didn't go to cave: farm (to produce wheat)
        for comp in remaining_warriors:
            environment.assign_group(comp, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        
        # Sort by urgency: those with higher ssm must leave first
        must_leave = []
        can_attack = []
        
        for comp in components:
            if comp.steps_since_meal >= 4:
                must_leave.append(comp)
            elif dragon_hp > 0:
                can_attack.append(comp)
            else:
                can_attack.append(comp)
        
        # Those that must leave, leave immediately - no exceptions
        for comp in must_leave:
            environment.assign_group(comp, "village")
        
        # Everyone else attacks
        for comp in can_attack:
            environment.assign_group(comp, "attack")
```