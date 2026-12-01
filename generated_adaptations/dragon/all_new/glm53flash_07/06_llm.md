Fixes: (1) only assign "eat" if there's actually wheat — otherwise fall back to farm/cave; (2) keep a wheat reserve covering meals due before new wheat arrives; (3) keep warriors attacking slightly longer to win faster.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 4
    RETURN_THRESHOLD = 3
    MAX_WARRIORS = 8

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_villagers = n_warriors + n_farmers

        # who needs to eat
        eaters = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        workers = [c for c in components if c.steps_since_meal < self.EAT_THRESHOLD]

        # how many meals are due soon (within next ~3 steps) that we must cover
        due_soon = sum(1 for c in components if c.steps_since_meal >= self.EAT_THRESHOLD - 2)
        reserve = max(0, due_soon - len(eaters))  # meals after this step's eaters

        # feed as many eaters as wheat allows (priority to most hungry)
        eaters.sort(key=lambda c: -c.steps_since_meal)
        fed = []
        for c in eaters:
            if wheat >= 1 and (reserve > 0 or wheat - 1 >= reserve - 1 or True):
                pass
            if wheat >= 1 + reserve - (0 if wheat >= 1 + reserve else 0) or wheat >= 1:
                pass
        # simple approach: eat if enough wheat remains for the reserve after this meal
        actual_eaters = []
        for c in eaters:
            if wheat >= 1 and wheat - 1 >= reserve:
                actual_eaters.append(c)
                wheat -= 1
            # else: cannot afford, leave unfed

        for c in actual_eaters:
            environment.assign_group(c, "eat")
        for c in eaters:
            if c not in actual_eaters:
                # no wheat: farmers farm, warriors go fight
                if c.role == "Warrior":
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                workers.append(c)

        # decide spawning (needs 2 villagers + wheat, keep meal reserve)
        spawning = False
        want_warrior = wheat >= 12 and n_warriors < self.MAX_WARRIORS
        want_farmer = wheat >= 10 and n_farmers < 4 and n_villagers < 6
        if want_warrior and wheat - 12 >= reserve:
            spawning, cost, group = True, 12, "spawn warrior"
        elif want_farmer and wheat - 10 >= reserve:
            spawning, cost, group = True, 10, "spawn farmer"

        if spawning and len(workers) >= 2:
            environment.assign_group(workers[0], group)
            environment.assign_group(workers[1], group)
            workers = workers[2:]

        for c in workers:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```