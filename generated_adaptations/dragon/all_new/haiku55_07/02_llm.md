## Strategy: "Fed Warrior Strike"

**Core idea:** Warriors do the damage (3 per attack vs. 1 for farmers), so the strategy sends fed warriors to the Cave and keeps farmers on the farm to produce wheat. Because villagers cannot eat in the Cave and starve after 6 steps without food, each warrior makes short raids and returns to the Village to eat before its hunger becomes dangerous.

**Village rules (`assign_in_village`):**
1. **Eat:** Any villager with `steps_since_meal >= 2` goes to "eat", most-hungry first, as long as wheat remains. This keeps everyone well below the 6-step starvation limit, with a margin for the return trip.
2. **Spawn:** If enough wheat remains after feeding (at least 12 for a warrior, with a small buffer) and there are at least two other fed farmers available, two farmers are assigned to "spawn warrior". Warriors are the damage dealers, so this is the preferred spawn.
3. **Cave:** Fed warriors (`steps_since_meal <= 1`, not already used for spawning or eating) go to "cave" to attack the Dragon.
4. **Farm:** Everyone else, including farmers, works on the "farm" to produce wheat.

**Cave rules (`assign_in_cave`):**
1. Warriors and farmers that have gone `>= 3` steps without eating return to the "village" so they can eat before starving.
2. Everyone else attacks, which maximizes damage output. Warriors are the main contributors, and farmers add 1 damage each while they remain fed.

**Why this should be fast:** Six warriors attacking each step deal about 18 damage per step, against the Dragon's 5 HP regeneration, so the Dragon should fall in roughly 8–10 steps once the attack is underway. Spawning more warriors from farm wheat speeds this further. The hunger thresholds ensure no villager starves while attacking.

**Safety:** Every component is assigned exactly once in each method. Attribute access uses `getattr` defaults, so a missing attribute does not crash the strategy.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Strategy:
      - Warriors do the damage, so fed warriors raid the Cave.
      - Farmers stay on the farm to produce wheat (and spawn new warriors when affordable).
      - Villagers that are getting hungry are sent to eat in the Village before they starve.
      - In the Cave, villagers that are getting hungry return to the Village to eat;
        everyone else keeps attacking.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat in village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 3   # go back to village from cave when steps_since_meal >= this
    WARRIOR_RAID_MAX_HUNGER = 1 # only fed warriors (<= this) leave for the cave
    WARRIOR_SPAWN_COST = 12
    WARRIOR_SPAWN_BUFFER = 2    # keep a little wheat for food after spawning

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = getattr(environment.farm, "wheat", 0)

        # Sort components by hunger (most hungry first)
        comps = sorted(
            components,
            key=lambda c: getattr(c, "steps_since_meal", 0),
            reverse=True,
        )

        assigned = set()

        # 1) Eating: feed hungry villagers while wheat is available
        for c in comps:
            if getattr(c, "steps_since_meal", 0) >= self.EAT_THRESHOLD_VILLAGE and wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(c)
                wheat -= 1

        remaining = [c for c in comps if c not in assigned]
        fed = [c for c in remaining if getattr(c, "steps_since_meal", 0) < self.EAT_THRESHOLD_VILLAGE]

        # 2) Spawning: spawn a warrior if we can afford it and have 2 fed farmers to use
        spawn_farmers = [c for c in fed if getattr(c, "role", "") == "Farmer"]
        if (wheat >= self.WARRIOR_SPAWN_COST + self.WARRIOR_SPAWN_BUFFER
                and len(spawn_farmers) >= 2
                and len(fed) >= 3):
            for c in spawn_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(c)
            wheat -= self.WARRIOR_SPAWN_COST

        remaining = [c for c in comps if c not in assigned]

        # 3) Raids: fed warriors go to the cave
        for c in remaining:
            if (getattr(c, "role", "") == "Warrior"
                    and getattr(c, "steps_since_meal", 0) <= self.WARRIOR_RAID_MAX_HUNGER
                    and getattr(c, "hp", 1) > 0):
                environment.assign_group(c, "cave")
                assigned.add(c)

        # 4) Everyone else works on the farm
        for c in comps:
            if c not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(c)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            if hunger >= self.RETURN_THRESHOLD_CAVE:
                # Go home to eat before starving
                environment.assign_group(c, "village")
            else:
                # Keep attacking the Dragon
                environment.assign_group(c, "attack")
```