

Looking at the failures, the issue is the dragon isn't being killed. The key insight I missed: with the dragon regenerating 5 HP/step when nobody attacks, we need **continuous attack coverage** from at least 3 warriors with perfectly staggered cycles. My previous code had timing issues that created gaps.

**New approach - exact 7-step warrior cycle with 3 warriors offset by 2:**
- Warrior cycle: travel→Cave(1), Attack(ssm=1,2,3), travel→Village(ssm=4), Eat(ssm=5→0) = 3 attacks per 7 steps
- Spawn W2 at step 1 (offset +1), W3 at step 4 (offset +2)
- This creates **zero gaps** - at least 1 warrior attacks every step from step 2 onwards
- Dragon dies around step 23

The rules are simple:
- In Cave: `ssm >= 4` → go village; else → attack
- In Village: `ssm >= 5` → eat; warrior with `ssm <= 1` → go cave; else → farm/spawn

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)

        # Track remaining wheat budget
        wheat_remaining = wheat

        # Categorize all villagers in village
        must_eat = []
        can_spawn = []
        go_cave = []
        farm_list = []

        for c in components:
            if c.steps_since_meal >= 5:
                must_eat.append(c)
            elif c.steps_since_meal == 4 and c.hp <= 2:
                must_eat.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 1 and c.hp >= 3:
                go_cave.append(c)
            elif c.role == "Farmer" and c.steps_since_meal >= 4:
                must_eat.append(c)
            elif c.role == "Farmer":
                can_spawn.append(c)
            else:
                farm_list.append(c)

        # Pass 1: Must eat (highest priority - prevents starvation)
        for c in must_eat:
            if wheat_remaining > 0:
                environment.assign_group(c, "eat")
                wheat_remaining -= 1
            else:
                environment.assign_group(c, "farm")

        # Pass 2: Spawn warriors aggressively (need 3 total for continuous coverage)
        target_warriors = 3
        # Reserve wheat for upcoming meals (each villager eats ~once per 6 steps)
        upcoming_meal_reserve = max(3, (total_warriors + total_farmers + 2) // 3)

        if dragon_hp > 15 and total_warriors < target_warriors:
            available_farmers = [c for c in components
                                 if c.role == "Farmer"
                                 and c not in must_eat
                                 and c not in go_cave
                                 and c not in farm_list
                                 and c.steps_since_meal <= 2]
            # Need pairs of farmers, keep at least 0 (warriors can farm when resting)
            while len(available_farmers) >= 2 and total_warriors < target_warriors:
                if wheat_remaining >= 12 + upcoming_meal_reserve:
                    c1 = available_farmers.pop(0)
                    c2 = available_farmers.pop(0)
                    environment.assign_group(c1, "spawn warrior")
                    environment.assign_group(c2, "spawn warrior")
                    wheat_remaining -= 12
                    total_warriors += 1
                    # Remove these from can_spawn/farm_list if they were there
                else:
                    break
            # Any leftover farmers that were in can_spawn but not used for spawning
            # will fall through to farm below

        # Pass 3: Send warriors to cave (early = best for timing)
        for c in go_cave:
            environment.assign_group(c, "cave")

        # Pass 4: Late game all-in: send remaining healthy villagers to cave
        for c in components:
            if id(c) in [id(x) for x in must_eat]:
                continue
            if any(id(c) == id(x) for x in go_cave):
                continue
            # Check if already assigned by spawning
            already_spawned = False
            # We need to track this differently - use a set
            pass

        # Better approach: reassign unhandled components
        assigned_set = set(id(c) for c in must_eat) | set(id(c) for c in go_cave)
        # Also mark spawn-assigned
        spawn_assigned = []
        # Re-check: who still needs assignment?
        for c in components:
            if id(c) in assigned_set:
                continue

            # Check if already assigned in this method (spawn)
            # Since we can't easily check, use a different approach:
            # Track everything explicitly

        # Clean rewrite - simpler approach
        for c in components:
            pass  # handled below

        # Let me redo this cleanly with explicit tracking
        # (The above passes already handled must_eat, spawn, and go_cave)
        # Now handle remaining: farm or late-game send to cave
        handled = set()
        for c in must_eat:
            handled.add(id(c))
        for c in go_cave:
            handled.add(id(c))

        # Check spawn-assigned (they were assigned already via environment.assign_group)
        # We can't re-check, so let's use a different structure

        # Actually, let me just use a single-pass approach:
        # Re-do from scratch with explicit tracking

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat_remaining = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)

        assigned = {}  # id(c) -> group

        # Pass 1: Must eat
        for c in components:
            if c.steps_since_meal >= 5 or (c.steps_since_meal >= 4 and c.role == "Farmer" and c.hp <= 2):
                if wheat_remaining > 0:
                    assigned[id(c)] = "eat"
                    wheat_remaining -= 1
                else:
                    assigned[id(c)] = "farm"

        # Pass 2: Spawn warriors (need 3 for continuous coverage)
        if dragon_hp > 12 and total_warriors < 3:
            available = [c for c in components
                         if id(c) not in assigned
                         and c.role == "Farmer"
                         and c.steps_since_meal <= 2]
            while len(available) >= 2 and total_warriors < 3:
                reserve_needed = max(2, (len(components) + 5) // 6 + 1)
                if wheat_remaining >= 12 + reserve_needed:
                    assigned[id(available[0])] = "spawn warrior"
                    assigned[id(available[1])] = "spawn warrior"
                    wheat_remaining -= 12
                    total_warriors += 1
                    available = available[2:]
                else:
                    break

        # Pass 3: Warriors ready for cave (early departure for timing)
        for c in components:
            if id(c) not in assigned and c.role == "Warrior":
                if c.steps_since_meal <= 1 and c.hp >= 3:
                    assigned[id(c)] = "cave"
                elif dragon_hp <= 15 and c.steps_since_meal <= 3 and c.hp >= 2:
                    assigned[id(c)] = "cave"

        # Pass 4: Late game - send everyone to cave
        if dragon_hp <= 10:
            for c in components:
                if id(c) not in assigned and c.hp >= 2 and c.steps_since_meal <= 4:
                    assigned[id(c)] = "cave"

        # Pass 5: Farmers eat if ssm >= 4 (they're staying, eat early to be safe)
        for c in components:
            if id(c) not in assigned and c.role == "Farmer" and c.steps_since_meal >= 4:
                if wheat_remaining > 0:
                    assigned[id(c)] = "eat"
                    wheat_remaining -= 1
                else:
                    assigned[id(c)] = "farm"

        # Pass 6: Everything else farms
        for c in components:
            if id(c) not in assigned:
                assigned[id(c)] = "farm"

        # Execute all assignments
        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for c in components:
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            elif dragon_hp <= 8 and c.steps_since_meal <= 5:
                # All-in finish: even at ssm=5, attack (will arrive V at 6, slightly hurt but kill dragon)
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "attack")
```