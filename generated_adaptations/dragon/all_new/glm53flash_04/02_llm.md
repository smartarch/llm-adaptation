**Strategy description**

- **Cave:** every villager attacks while `steps_since_meal <= 4`; once hungry enough (`>= 5`) they are sent back to the Village so they arrive just in time to eat before starving. This gives a ~6-step cycle with 3 attacks per warrior.
- **Village:**
  - Any villager with `steps_since_meal >= 5` is assigned to **eat** (safely inside the 6-step starve window).
  - Healthy, well-fed **warriors** are sent to the **cave** (up to a target number of attackers), so damage on the Dragon is continuous (important, since it regenerates once attacked).
  - Remaining villagers **farm**.
  - When wheat is plentiful, pairs of idle villagers are assigned to **spawn** new villagers (alternating warriors/farmers) to grow the workforce.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.max_attackers = 4
        self.spawn_toggle = 0

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        eaters = []
        warriors = []
        farmers = []
        for c in components:
            if c.steps_since_meal >= 5:
                eaters.append(c)
            elif c.role == "Warrior":
                warriors.append(c)
            else:
                farmers.append(c)

        # Hungry villagers must eat (resets their hunger counter)
        for c in eaters:
            environment.assign_group(c, "eat")

        # Send healthy, recently-fed warriors to attack the Dragon
        attackers_needed = max(0, self.max_attackers - warriors_in_cave)
        candidates = [w for w in warriors if w.hp >= 4 and w.steps_since_meal <= 2]
        candidates.sort(key=lambda w: -w.hp)
        to_cave = set(candidates[:attackers_needed])

        for c in warriors:
            if c in to_cave:
                environment.assign_group(c, "cave")

        # Spawn new villagers when we can afford it
        spawnable = [c for c in warriors if c not in to_cave] + list(farmers)
        pairs = len(spawnable) // 2
        while pairs > 0 and wheat >= 24:
            pair = spawnable[:2]
            spawnable = spawnable[2:]
            pairs -= 1
            if self.spawn_toggle % 2 == 0:
                wheat -= 24
                group = "spawn warrior"
            else:
                wheat -= 20
                group = "spawn farmer"
            for c in pair:
                environment.assign_group(c, group)
            self.spawn_toggle += 1

        # Everyone else farms
        for c in components:
            if c.steps_since_meal < 5:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Return home in time to eat before starving (travel takes 1 step)
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```