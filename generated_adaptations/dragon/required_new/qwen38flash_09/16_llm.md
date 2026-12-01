

Looking at the failures carefully, I see the fundamental issue: my warrior cycling was leaving gaps where the dragon regens 5 HP/step. With 2 warriors offset by 3 steps, the cycle is exactly 6 steps with 3 attacks each, giving constant 3 dmg/step (33 steps needed - just over the 30-step limit). I need either 3 warriors or a more efficient use of cycles.

**Key insights:**
1. A warrior in cave at ssm=4 must leave (arrive village ssm=5, eat immediately). At ssm=5 in cave, attacking works but next step ssm=6 = starving. So best to leave at ssm=4 (arrive ssm=5, eat) giving 4 attacks but 2 dead travel steps.
2. For continuous coverage with 2 warriors: W1 attacks ssm 1-3, leaves at ssm 4; W2 offset by ~3-4. The 7-step cycle (arrive ssm 1, 4 attacks, leave at 4, arrive village ssm 5, eat) gives better damage density than 6-step.
3. With 2 warriors offset by 3.5 in a 7-step cycle: step pattern ~1.71 attacks/step avg → 5.14 dmg/step → 20 steps. But offset won't be exactly 3.5.
4. Spawning: use 2 farmers per warrior. After first spawn, only 1 farmer + 2 warriors remain. Second spawn needs to wait until villagers return.

**Strategy:**
- Send W1 to cave immediately. Spawn W2 using both farmers.
- W2 enters cave shortly after. Natural offset ≈ 2-3 steps.
- Warriors cycle: cave 4 attacks (ssm 1-4), travel out, eat. 
- When dragon ≤ 20, all-in: send farmers too, even slightly hungry.
- If 3rd warrior can be spawned, do so.
- Track wheat carefully, always reserve enough for upcoming meals.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        num_warriors = len(environment.warriors)
        num_farmers = len(environment.farmers)
        total_villagers = num_warriors + num_farmers

        wheat_remaining = wheat
        assigned = {}  # id(c) -> group string

        def assign(c, group):
            assigned[id(c)] = group
            if group == "eat":
                wheat_remaining -= 1
            elif group == "spawn warrior":
                wheat_remaining -= 12
            elif group == "spawn farmer":
                wheat_remaining -= 10

        # Pass 1: Hard requirements - must eat (ssm >= 5) to prevent starvation
        for c in components:
            if c.steps_since_meal >= 5:
                if wheat_remaining >= 1:
                    assign(c, "eat")
                else:
                    # No wheat! Must still eat - farm instead (will take damage)
                    assign(c, "farm")

        # Pass 2: Warriors at ssm == 4 in village: eat now (or farm; if farm, ssm=5 next step forces eat)
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.steps_since_meal == 4:
                if wheat_remaining >= 1:
                    assign(c, "eat")
                else:
                    assign(c, "farm")

        # Pass 3: Aggressively spawn warriors
        target_warriors = 3
        if dragon_hp <= 30:
            target_warriors = 2  # no more spawning, attack time
        if dragon_hp <= 15:
            target_warriors = 0

        # Estimate upcoming meals needed soon
        upcoming_meals = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 3:
                upcoming_meals += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 3:
                upcoming_meals += 1
        wheat_reserve = upcoming_meals + 2  # safety buffer

        if dragon_hp > 25 and num_warriors < target_warriors:
            # Find pairs of farmers for spawning (any 2 unassigned villagers work, prefer farmers)
            while num_warriors < target_warriors and dragon_hp > 25:
                avail = [c for c in components if id(c) not in assigned]
                farmer_pairs = [c for c in avail if c.role == "Farmer" and c.steps_since_meal <= 2]
                if len(farmer_pairs) >= 2 and wheat_remaining >= 12 + wheat_reserve:
                    assign(farmer_pairs[0], "spawn warrior")
                    assign(farmer_pairs[1], "spawn warrior")
                    num_warriors += 1
                else:
                    break

        # Pass 4: Send warriors to cave
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                if c.hp >= 3 and c.steps_since_meal <= 2:
                    assign(c, "cave")
                elif c.hp >= 2 and c.steps_since_meal <= 3 and dragon_hp <= 30:
                    assign(c, "cave")
                elif c.hp >= 1 and dragon_hp <= 12 and c.steps_since_meal <= 4:
                    # Desperate all-in
                    assign(c, "cave")

        # Pass 5: Farmers - send to cave only in late-game all-in
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Farmer":
                if dragon_hp <= 15 and c.steps_since_meal <= 3 and c.hp >= 2:
                    assign(c, "cave")
                elif dragon_hp <= 8 and c.steps_since_meal <= 4 and c.hp >= 1:
                    assign(c, "cave")

        # Pass 6: Default - farm (produces wheat)
        for c in components:
            if id(c) not in assigned:
                assign(c, "farm")

        # Execute
        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for c in components:
            # Must leave if ssm >= 4: travel 1 step → arrive village ssm=5 → eat (safe)
            # If ssm=5 in cave, attacking is OK (last valid step), but MUST leave now
            # If ssm >= 6, starving (no damage + lose HP), must leave immediately
            if c.steps_since_meal >= 6:
                # Already starving - just go back
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= 4:
                # Travel back now; arrive village at ssm=5, eat
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                # Too hurt, go back to village
                environment.assign_group(c, "village")
            elif c.hp <= 2 and dragon_hp > 20:
                # Hurt but dragon still strong, retreat
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```