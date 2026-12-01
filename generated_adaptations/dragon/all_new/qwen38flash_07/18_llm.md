

Looking at the deeper issues: warriors weren't being staggered properly (causing simultaneous return/eat gaps where dragon regenerates), and not enough warriors were spawned to replace those killed by dragon counterattacks. With only ~1 effective attack/step the dragon regens more than we deal. Need 4+ warriors staggered to deal net 6 dmg/step.

Key insight: a warrior with ssm=0 vs ssm=1 going to cave creates natural phase offsets (they arrive with ssm=1 vs ssm=2), giving staggering for free! And we MUST keep spawning warriors because the dragon's 20% eat-one kills them over time.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _all_villagers(self, env):
        out = []
        try:
            out.extend(list(env.warriors))
        except (TypeError, AttributeError):
            pass
        try:
            out.extend(list(env.farmers))
        except (TypeError, AttributeError):
            pass
        return out

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        all_v = self._all_villagers(environment)
        num_warriors = sum(1 for v in all_v if v.role == "Warrior")
        total = len(all_v)

        # Phase 1: categorize
        eaters = []
        to_cave = []
        idle_farmers = []

        for c in components:
            if c.role == "Warrior":
                if c.steps_since_meal >= 4:
                    eaters.append(c)
                elif c.steps_since_meal <= 2:
                    # ssm 0,1,2 all OK to send: arrive at 1,2,3 → at least 1 attack
                    # Different ssm values create natural stagger!
                    to_cave.append(c)
                else:
                    # ssm=3: eating resets to 0 for next cycle
                    eaters.append(c)
            else:
                if c.steps_since_meal >= 4:
                    eaters.append(c)
                else:
                    idle_farmers.append(c)

        assigned = set()

        # Phase 2: Assign eaters (must respect wheat availability)
        for c in eaters:
            if wheat > 0:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # Phase 3: Spawn warriors aggressively - they die fast to dragon
        # Need 2 idle farmers per spawn, 12 wheat
        # Always want more warriors until we have enough sustained attackers
        want_warriors = num_warriors < 8
        # Reserve some wheat: 1 per villager that needs meal soon
        soon_eaters = sum(1 for v in all_v
                          if (v.location == "Cave" and v.steps_since_meal >= 3)
                          or (v.location == "Village" and v.steps_since_meal >= 4))
        reserved = soon_eaters + 1

        spawnable = [c for c in idle_farmers if id(c) not in assigned and c.steps_since_meal <= 2]
        idx = 0
        while idx + 1 < len(spawnable) and want_warriors:
            pair_cost = 12
            if wheat >= pair_cost + reserved:
                c1 = spawnable[idx]
                c2 = spawnable[idx + 1]
                environment.assign_group(c1, "spawn warrior")
                environment.assign_group(c2, "spawn warrior")
                wheat -= pair_cost
                num_warriors += 1
                assigned.add(id(c1))
                assigned.add(id(c2))
                idx += 2
                want_warriors = num_warriors < 8
            else:
                break

        # Spawn farmers only if very few villagers
        if total < 4:
            remaining_spawnable = [c for c in idle_farmers if id(c) not in assigned]
            idx = 0
            while idx + 1 < len(remaining_spawnable) and wheat >= 10 + reserved:
                c1 = remaining_spawnable[idx]
                c2 = remaining_spawnable[idx + 1]
                environment.assign_group(c1, "spawn farmer")
                environment.assign_group(c2, "spawn farmer")
                wheat -= 10
                total += 1
                assigned.add(id(c1))
                assigned.add(id(c2))
                idx += 2

        # Phase 4: Send ready warriors to cave
        for c in to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        # Phase 5: everyone else farms
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        for c in components:
            # At ssm=4, must leave now. Travel→5, eat→0. Safe.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```