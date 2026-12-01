To get 2 attacks per cave trip: send warriors to the Cave only when freshly fed (`steps_since_meal == 0`) and let them stay until `steps_since_meal >= 4`. Then they arrive hungry-free, attack twice, and still get home in time to eat before starving (worst case ssm=5 in village → eat at threshold 4). Also, farmers farm every step, maximizing wheat and thus faster warrior spawning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 4
    RETURN_THRESHOLD = 4
    MAX_WARRIORS = 8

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

        # 2) Reserve for upcoming meals (limits spawning, not eating)
        reserve = sum(
            1 for c in components
            if c.steps_since_meal >= self.EAT_THRESHOLD - 1 and c not in assigned
        )

        workers = [c for c in components if c not in assigned]

        # 3) Spawning (needs 2 villagers + wheat, keeping reserve)
        group, cost = None, 0
        if wheat - reserve >= 12 and n_warriors < self.MAX_WARRIORS:
            group, cost = "spawn warrior", 12
        elif wheat - reserve >= 10 and n_farmers < 4 and n_villagers < 6:
            group, cost = "spawn farmer", 10
        if group is not None and len(workers) >= 2:
            workers.sort(key=lambda c: c.steps_since_meal)
            put(workers[0], group)
            put(workers[1], group)
            workers = [c for c in workers if c not in assigned]

        # 4) Work: warriors go to the Cave only when freshly fed (ssm == 0),
        #    so they can attack at least twice before having to return.
        for c in workers:
            if c.role == "Warrior" and c.steps_since_meal == 0:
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