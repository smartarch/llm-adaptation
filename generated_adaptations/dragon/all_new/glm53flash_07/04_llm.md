The main bug: I used indices instead of group names — `assign_group` requires the group name string (e.g., `"farm"`), so all assignments were invalid. I also improved the logic: villagers return from the cave earlier (at 3 steps without a meal) so they can eat in time, warriors are spawned aggressively when wheat allows, and farmers keep farming.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 4          # eat in village when this close to starving
    RETURN_THRESHOLD = 3       # cave villagers head home at this point
    MAX_WARRIORS = 8

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        n_villagers = n_warriors + n_farmers
        spawn_pair = []  # collect up to 2 villagers for spawning

        # First pass: eating
        eaters = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        workers = [c for c in components if c.steps_since_meal < self.EAT_THRESHOLD]

        for c in eaters:
            environment.assign_group(c, "eat")

        # Decide spawning (needs 2 villagers + wheat)
        spawning = False
        if wheat >= 12 and n_warriors < self.MAX_WARRIORS:
            # keep reserve of meals for everyone
            if wheat - 12 >= max(0, n_villagers - 2):
                spawning = True
        elif wheat >= 10 and n_farmers < 4 and n_villagers < 6:
            if wheat - 10 >= max(0, n_villagers - 2):
                spawning = True

        if spawning:
            # prefer spawning warriors
            want_warrior = wheat >= 12 and n_warriors < self.MAX_WARRIORS
            cost = 12 if want_warrior else 10
            pair = workers[:2]
            if len(pair) == 2:
                environment.assign_group(pair[0], "spawn warrior" if want_warrior else "spawn farmer")
                environment.assign_group(pair[1], "spawn warrior" if want_warrior else "spawn farmer")
                workers = workers[2:]
                wheat -= cost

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