

Looking at the test failures, the main issues are:
1. Assigning villagers to "eat" without checking wheat availability
2. Not all components being assigned
3. Wheat economy not balanced, leading to starvation
4. Dragon not killed due to ineffective attack strategy (dragon regens 5 HP/step when no one attacks; 1 warrior can never outpace this)

**Key insight**: Dragon doesn't regen if ANYONE attacks. So we need continuous attack coverage. With 2 perfectly-offset warriors (6-step cycle, 3 attack + 3 rest), we get constant 1 attacker (3 dmg/step, 34 steps — too slow). With 3 warriors (offset by 2), we get ~1.5 attackers/step avg → 4.5 dmg/step → ~22 steps. We must aggressively spawn warriors, even at the cost of farmers (warriors can farm when resting, producing 2/step each, which easily supports the food demand of 0.5 wheat/step for 3 villagers).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat_left = environment.farm.wheat
        num_warriors = len(environment.warriors)
        total_villagers = num_warriors + len(environment.farmers)

        # Categorize villagers by urgency/role
        must_eat = []       # ssm >= 5 OR very low HP
        soon_eat = []       # ssm == 4 OR low HP
        ready_warriors = [] # warriors that can go to cave
        farmers_pool = []   # farmers not urgent

        for c in components:
            if c.steps_since_meal >= 5 or c.hp <= 1:
                must_eat.append(c)
            elif c.steps_since_meal == 4 or c.hp <= 2:
                soon_eat.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 3:
                ready_warriors.append(c)
            else:
                farmers_pool.append(c)

        # Phase 1: Feed must_eat (highest priority)
        for c in must_eat:
            if wheat_left > 0:
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                # No wheat - fallback to farm (will starve, but we'll try to avoid this)
                environment.assign_group(c, "farm")

        # Phase 2: Spawn warriors aggressively if we need them
        # Strategy: sacrifice 2 farmers to get 1 warrior when dragon HP is still high.
        # Keep at least 2 farmers in pool if possible (or allow 0 if we have many warriors).
        # Need enough wheat after meals reserve.
        # Reserve wheat for upcoming eaters (soon_eat + cave villagers coming back).
        reserve = max(5, len(soon_eat) + 3)
        target_warriors = 3 if dragon_hp > 30 else (2 if dragon_hp > 15 else 1)

        while (
            num_warriors < target_warriors
            and len(farmers_pool) >= 4   # keep at least 2 after spawning
            and wheat_left - reserve >= 12
        ):
            c1 = farmers_pool.pop(0)
            c2 = farmers_pool.pop(0)
            environment.assign_group(c1, "spawn warrior")
            environment.assign_group(c2, "spawn warrior")
            wheat_left -= 12
            num_warriors += 1

        # Phase 3: Handle soon_eat (eat if we can afford it, otherwise farm)
        for c in soon_eat:
            if wheat_left > 0 and (wheat_left > reserve // 2 or c.hp <= 2):
                environment.assign_group(c, "eat")
                wheat_left -= 1
            else:
                environment.assign_group(c, "farm")

        # Phase 4: Send warriors to cave
        ready_warriors.sort(key=lambda x: x.steps_since_meal)
        for c in ready_warriors:
            environment.assign_group(c, "cave")

        # Phase 5: Distribute remaining farmers
        # Need enough farmers (or farming warriors) to feed everyone.
        # With few villagers, 1-2 farmers is plenty.
        num_farmers_in_pool = len(farmers_pool)
        min_farmers_needed = max(1, (total_villagers + 9) // 10 + 1)

        farmers_kept_farming = 0
        for c in farmers_pool:
            if farmers_kept_farming < min_farmers_needed:
                environment.assign_group(c, "farm")
                farmers_kept_farming += 1
            elif dragon_hp <= 20 and c.hp >= 3 and c.steps_since_meal <= 2:
                # Late-game all-in: send extra farmers to attack
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
                farmers_kept_farming += 1

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        # In cave: leave if starving soon or nearly dead. Otherwise attack.
        # ssm=4 in cave -> travel 1 step, arrive village ssm=5, eat -> safe.
        # ssm=5 in cave -> travel, arrive village ssm=6, already starving. Bad.
        # So we must leave at ssm <= 4. Use 4 as threshold.
        for c in components:
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            elif dragon_hp <= 10 and c.hp >= 2:
                # Finish the dragon aggressively
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "attack")
```