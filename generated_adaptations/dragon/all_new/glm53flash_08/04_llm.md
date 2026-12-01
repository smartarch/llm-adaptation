## Fixed Strategy

Bugs fixed and improvements:

1. **Repeated assignment bug**: I used `c not in hungry` which relies on value equality — two distinct villagers with identical attributes confused the filtering, causing some components to be assigned twice and others never. Now all filtering uses `id()`-based identity sets, and each component is assigned exactly once.
2. **Warrior spawning**: when there are no warriors anywhere, two villagers are immediately pulled off farming to spawn a warrior (with a food reserve kept).
3. **Early-game economy**: when the population is small (< 5) and wheat is sufficient (keeping a one-meal-per-villager reserve), two free farmers spawn a new farmer instead of farming; with a big surplus, spawn warriors.
4. **Faster kill**: all fed, healthy warriors are sent to the Cave every step; in the Cave, anyone hungry (>= 3 steps since meal) or nearly dead (hp <= 1) returns home, everyone else attacks — ensuring near-constant damage so the Dragon rarely regenerates.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD_VILLAGE = 4   # eat when this hungry in the village
    EAT_THRESHOLD_CAVE = 3      # head home when this hungry in the cave

    def assign_in_village(self, components, environment, group_ids, step: int):
        assigned = set()

        def put(c, group):
            if id(c) not in assigned:
                assigned.add(id(c))
                environment.assign_group(c, group)

        wheat = environment.farm.wheat
        all_villagers = list(environment.farmers) + list(environment.warriors)
        n_villagers = len(all_villagers)
        no_warriors = len(environment.warriors) == 0

        # 1) hungry villagers eat first
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE]
        for c in hungry:
            put(c, "eat")

        # 2) decide spawning
        free = [c for c in components if id(c) not in assigned]
        farmers_free = [c for c in free if c.role == "Farmer"]
        spawn_group = None
        spawn_pair = None

        # food reserve: one meal for every villager
        reserve = n_villagers
        affordable = wheat - reserve

        if no_warriors and affordable >= 12 and len(free) >= 2:
            # urgent: need someone who can attack the Dragon
            spawn_pair = free[:2]
            spawn_group = "spawn warrior"
        elif affordable >= 12 and len(farmers_free) >= 2 and (
            n_villagers < 5 or affordable >= 30
        ):
            spawn_pair = farmers_free[:2]
            spawn_group = "spawn farmer" if (n_villagers < 5 or affordable < 30) else "spawn warrior"

        if spawn_pair:
            for c in spawn_pair:
                put(c, spawn_group)

        # 3) remaining villagers: warriors go fight, farmers farm
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= 1 and c.hp >= 3:
                put(c, "cave")
            else:
                put(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # go home to eat in time, or if too weak to be useful
            if c.steps_since_meal >= self.EAT_THRESHOLD_CAVE or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```