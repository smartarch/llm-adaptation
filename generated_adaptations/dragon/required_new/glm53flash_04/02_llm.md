## Strategy

- **Eating first**: Any villager in the Village with `steps_since_meal >= 4` is assigned to "eat" (so they eat well before starving at 6). In the Cave, hungry villagers (`steps_since_meal >= 4`) are sent back to the Village so they can eat next step.
- **Farmers** in the Village work on the farm to build up wheat.
- **Warriors** in the Village go to the Cave and attack the Dragon; in the Cave they attack unless hungry.
- **Spawning**: If we have few villagers and surplus wheat (keeping a food buffer for eating and travel), pairs of villagers are assigned to spawn groups — farmers first (to grow the economy), then warriors.
- Wheat buffer: keep enough wheat to feed everyone a few meals plus travel costs before spending it on spawning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total = len(environment.farmers) + len(environment.warriors)

        # Everyone about to starve must eat first.
        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")
        fed = [c for c in components if c.steps_since_meal < 4]

        # Reserve wheat for upcoming meals (villagers in cave also need to eat).
        in_cave = [v for v in environment.farmers + environment.warriors
                   if v.location == "Cave"]
        reserve = (len(in_cave) + len(fed)) * 3

        remaining = [c for c in fed]

        # Spawning: only if population is small and wheat is sufficient.
        spawned_pairs = False
        if total < 10:
            # Prefer spawning farmers early for economy, then warriors.
            want_farmer = total < 6
            cost = 10 if want_farmer else 12
            group = "spawn farmer" if want_farmer else "spawn warrior"
            if wheat - reserve >= cost and len(remaining) >= 2:
                environment.assign_group(remaining[0], group)
                environment.assign_group(remaining[1], group)
                remaining = remaining[2:]
                spawned_pairs = True

        # Rest: farmers farm, warriors head to the Cave.
        for c in remaining:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Go home before starving; travel takes a step, so leave early.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```