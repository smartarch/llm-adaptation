

Looking at all the failures, I see these key issues:

1. **Dragon not killed**: Warriors weren't being sent to cave consistently (eating too eagerly at ssm>=2 instead of only ssm>=4), and not enough warriors spawned to maintain continuous attacks.
2. **No warriors spawned**: Spawning was gated behind overly conservative wheat reserves.
3. **"Didn't attack 2 times"**: Warriors sent to cave arrived too late in their hunger cycle.

The correct cycle: warrior eats at ssm>=4, then with ssm=0 goes to cave, arrives ssm=1, attacks ssm=1→2→3, leaves cave at ssm=4, arrives village ssm=5, eats → ssm=0. That gives **3 attacks per 6-step cycle**.

With 3+ warriors staggered by ~2 steps, at least 1 always attacks (preventing dragon regen), dealing net 3+/step → kill in ~34 steps. With 4+ warriors, ~2 attack avg → 6/step → ~17 steps.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _get_all_villagers(self, environment):
        result = []
        try:
            result.extend(list(environment.warriors))
        except (TypeError, AttributeError):
            pass
        try:
            result.extend(list(environment.farmers))
        except (TypeError, AttributeError):
            pass
        return result

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        avail = environment.farm.wheat
        all_villagers = self._get_all_villagers(environment)
        num_warriors = sum(1 for v in all_villagers if v.role == "Warrior")
        total_villagers = len(all_villagers)

        # Categorize components in this village
        eat_list = []
        cave_list = []
        farm_list = []

        for c in components:
            if c.steps_since_meal >= 4:
                # Must eat THIS step (next step ssm=5 is last safe, ssm=6 starves)
                eat_list.append(c)
            elif c.role == "Warrior":
                if c.steps_since_meal <= 1:
                    # Fresh warrior: travel to cave (1 step), arrive ssm=1 or 2
                    # Attack 2-3 times, leave at ssm=4
                    cave_list.append(c)
                else:
                    # ssm 2-3: eat now to reset, ready to deploy next cycle
                    eat_list.append(c)
            else:
                farm_list.append(c)

        assigned_ids = set()

        # 1) Assign eaters (check wheat availability!)
        for c in eat_list:
            if avail > 0:
                environment.assign_group(c, "eat")
                avail -= 1
            else:
                # No wheat! Must farm to produce some
                environment.assign_group(c, "farm")
            assigned_ids.add(id(c))

        # 2) Assign warriors to cave
        for c in cave_list:
            environment.assign_group(c, "cave")
            assigned_ids.add(id(c))

        # 3) Spawning logic
        # Count how many meals will be needed very soon (villagers who can't delay)
        imminent_meals = 0
        for v in all_villagers:
            if v.location == "Cave" and v.steps_since_meal >= 4:
                imminent_meals += 1
        for c in components:
            if id(c) in assigned_ids:
                continue  # already counted

        # How many farmer pairs are available for spawning?
        # Keep at least 2 farmers farming for economy (or 1 if desperate)
        min_farmers_farming = 2 if total_villagers >= 6 else 1
        spawn_candidates = [c for c in farm_list
                           if id(c) not in assigned_ids and c.steps_since_meal <= 3]
        num_farmers_left = len([c for c in farm_list if id(c) not in assigned_ids])
        usable_for_spawn = max(0, num_farmers_left - min_farmers_farming)
        max_pairs = usable_for_spawn // 2

        idx = 0
        used_in_spawn = set()

        # Spawn warriors aggressively - they are our damage dealers
        for _ in range(max_pairs):
            if idx + 1 >= len(spawn_candidates):
                break
            c1 = spawn_candidates[idx]
            c2 = spawn_candidates[idx + 1]
            cost = 12

            if num_warriors < 6 and avail >= cost:
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                avail -= cost
                used_in_spawn.add(id(c1))
                used_in_spawn.add(id(c2))
                idx += 2
                num_warriors += 1
            elif total_villagers < 4 and avail >= 10:
                environment.assign_group(c1, "spawn farmer")
                environment.assign_group(c2, "spawn farmer")
                avail -= 10
                used_in_spawn.add(id(c1))
                used_in_spawn.add(id(c2))
                idx += 2
                total_villagers += 1
            elif num_warriors == 0 and avail >= 12:
                # Critical: no warriors at all!
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                avail -= 12
                used_in_spawn.add(id(c1))
                used_in_spawn.add(id(c2))
                idx += 2
                num_warriors += 1
            else:
                break

        # 4) All remaining unassigned components go to farm
        for c in components:
            if id(c) not in assigned_ids:
                environment.assign_group(c, "farm")
                assigned_ids.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            # At ssm>=4, must return to village. Travel=1 step → arrive ssm=5,
            # eat immediately → ssm=0. Safe (never hits 6).
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                # Too weak to survive dragon counterattack
                environment.assign_group(c, "village")
            else:
                # Attack! Prevents dragon regeneration.
                environment.assign_group(c, "attack")
```