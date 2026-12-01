To kill faster, we need more damage output earlier. Improvements: (1) warriors are sent to the Cave whenever `steps_since_meal <= 1` (they still get ≥2 attacks and return in time), so warrior throughput increases; (2) raise the warrior cap and always prefer spawning warriors while wheat allows; (3) be less conservative with the wheat reserve — a single meal is always safe to spend since farmers produce wheat every step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 4
    RETURN_THRESHOLD = 4
    MAX_WARRIORS = 12

    def assign_in_village(self, components, environment, group_ids, step: int):
        assigned = set()
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_villagers = n_warriors + n_farmers

        def put(c, group):
            if c not in assigned:
                environment.assign_group(c, group)
                assigned.add(c)

        # 1) Feed the hungry (most hungry first)
        eaters = sorted(
            (c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD),
            key=lambda c: -c.steps_since_meal,
        )
        for c in eaters:
            if wheat >= 1:
                put(c, "eat")
                wheat -= 1

        # 2) Reserve: meals due next step for the not-yet-fed villagers
        reserve = sum(
            1 for c in components
            if c.steps_since_meal >= self.EAT_THRESHOLD - 1 and c not in assigned
        )

        workers = [c for c in components if c not in assigned]

        # 3) Spawning: prefer warriors aggressively, keep reserve for meals
        group, cost = None, 0
        if wheat - reserve >= 12 and n_warriors < self.MAX_WARRIORS:
            group, cost = "spawn warrior", 12
        elif wheat - reserve >= 10 and n_farmers < 6 and n_villagers < 10:
            group, cost = "spawn farmer", 10
        if group is not None and len(workers) >= 2:
            workers.sort(key=lambda c: c.steps_since_meal)
            put(workers[0], group)
            put(workers[1], group)
            workers = [c for c in workers if c not in assigned]

        # 4) Work: freshly fed warriors go attack; everyone else farms
        for c in workers:
            if c.role == "Warrior" and c.steps_since_meal <= 1:
                put(c, "cave")
            else:
                put(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```