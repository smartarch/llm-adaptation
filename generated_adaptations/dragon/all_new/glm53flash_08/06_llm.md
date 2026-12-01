## Improved Strategy

Changes to shorten the kill time (24 → lower):

1. **Longer cave rotations**: villagers now stay in the Cave until `steps_since_meal >= 4` (they arrive home at 5 and eat then, still safely before the 6-step starvation). This gives **4 attack steps per cycle instead of 3** (~30% more damage per warrior).
2. **Aggressive warrior spawning**: whenever wheat (minus a one-meal-per-villager reserve) covers a warrior, two free villagers spawn one — warriors are the bottleneck for killing the Dragon, and the farmer economy (5 wheat/step each) recovers the cost quickly.
3. **Farmers spawn early** while population < 5 to bootstrap the economy, then switch to warriors.
4. **Warriors attack as soon as they're fed** (`steps_since_meal <= 1`) — no idle time in the village.
5. Staggering from natural meal cycles means someone is almost always attacking, so the Dragon rarely regenerates 5 HP.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD_VILLAGE = 4   # eat when this hungry in the village (arrivals from cave eat immediately)
    EAT_THRESHOLD_CAVE = 4      # leave cave when this hungry; arrive home at 5, eat then

    def assign_in_village(self, components, environment, group_ids, step: int):
        assigned = set()

        def put(c, group):
            if id(c) not in assigned:
                assigned.add(id(c))
                environment.assign_group(c, group)

        wheat = environment.farm.wheat
        n_villagers = len(environment.farmers) + len(environment.warriors)
        no_warriors = len(environment.warriors) == 0

        # 1) hungry villagers eat first (this also covers arrivals from the cave)
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE:
                put(c, "eat")

        free = [c for c in components if id(c) not in assigned]
        farmers_free = [c for c in free if c.role == "Farmer"]

        # 2) spawning decisions
        affordable = wheat - n_villagers  # keep a one-meal-per-villager reserve
        spawn_pair, spawn_group = None, None
        if affordable >= 12 and len(free) >= 2:
            if no_warriors:
                # urgent: need attackers
                spawn_pair, spawn_group = free[:2], "spawn warrior"
            elif n_villagers < 5 and len(farmers_free) >= 2:
                # bootstrap economy
                spawn_pair, spawn_group = farmers_free[:2], "spawn farmer"
            elif affordable >= 12 and len(farmers_free) >= 2 and n_villagers >= 5:
                # strong economy: churn out warriors to kill the dragon faster
                spawn_pair, spawn_group = farmers_free[:2], "spawn warrior"

        if spawn_pair:
            for c in spawn_pair:
                put(c, spawn_group)

        # 3) everyone else: fed healthy warriors go fight, rest farms
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= 1 and c.hp >= 3:
                put(c, "cave")
            else:
                put(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # head home so we can eat before starving (arrive at 5, eat immediately)
            if c.steps_since_meal >= self.EAT_THRESHOLD_CAVE or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```