## Strategy: "Feed-then-strike" rotation

The Dragon has 100 HP and regenerates 5 HP per step once attacked, so the fight is mostly a damage race. Warriors deal 3 damage per attack, versus 1 for farmers, so the strategy sends as many villagers as possible to the Cave to attack, while keeping them fed.

**Village (`assign_in_village`)**
1. **Eat first:** Any villager with `steps_since_meal >= 2` goes to the "eat" group. This keeps everyone well inside the 6-step starvation limit, since a villager can be away for at most a few steps.
2. **Spawn warriors when affordable:** After reserving wheat for the meals, if at least 12 wheat remains and two unassigned villagers are available, the first two of them go to "spawn warrior". Warriors are the best damage dealers, so they are the preferred spawn.
3. **Send fresh warriors to the Cave:** Warriors that just ate (`steps_since_meal <= 1`) go to the "cave". They arrive with a full food buffer.
4. **Farm everyone else:** Remaining farmers and any other villagers go to "farm" to produce wheat for meals and spawns.

**Cave (`assign_in_cave`)**
1. **Return to eat:** Any villager with `steps_since_meal >= 3` goes to "village". The threshold leaves a margin: the trip takes one step, and the villager eats on arrival, well before the 6-step starvation limit.
2. **Attack:** All other villagers in the Cave go to "attack". Starving villagers deal no damage, so the threshold above also keeps damage output high.

The strategy is greedy. It maximises damage per step and keeps the attackers fed, which should get the Dragon down before the 30-step limit. The Dragon's retaliation (1 damage to everyone in the Cave, or a villager eaten) is accepted as a cost; the strategy does not hold back attackers to avoid it.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Greedy 'feed-then-strike' strategy:
    - Village: feed villagers that are getting hungry, spawn warriors when wheat allows,
      send freshly fed warriors to the Cave, and farm with everyone else.
    - Cave: attack with everyone who is not close to starving; return hungry villagers
      to the Village to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat when this many steps have passed without a meal
    RETURN_THRESHOLD_CAVE = 3   # go back to eat when this many steps have passed
    SPAWN_COST_WARRIOR = 12
    SPAWN_GROUP_SIZE = 2
    CAVE_READY_STEPS = 1        # warriors this fresh (or fresher) may leave for the Cave

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assignments = {}

        # 1) Feed hungry villagers first (each meal costs 1 wheat).
        remaining = []
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE:
                assignments[c] = "eat"
                wheat -= 1
            else:
                remaining.append(c)

        # 2) Spawn a warrior if enough wheat is left and two villagers are available.
        spawn_candidates = [c for c in remaining if c.role == "Warrior"] + \
                           [c for c in remaining if c.role != "Warrior"]
        if wheat >= self.SPAWN_COST_WARRIOR and len(remaining) >= self.SPAWN_GROUP_SIZE:
            # Prefer farmers as spawn inputs so that warriors stay available for the Cave.
            spawners = [c for c in remaining if c.role != "Warrior"][:self.SPAWN_GROUP_SIZE]
            if len(spawners) < self.SPAWN_GROUP_SIZE:
                spawners = spawn_candidates[:self.SPAWN_GROUP_SIZE]
            for c in spawners:
                assignments[c] = "spawn warrior"
            remaining = [c for c in remaining if c not in spawners]
            wheat -= self.SPAWN_COST_WARRIOR

        # 3) Send fresh warriors to the Cave; farm with everyone else.
        for c in remaining:
            if c.role == "Warrior" and c.steps_since_meal <= self.CAVE_READY_STEPS:
                assignments[c] = "cave"
            else:
                assignments[c] = "farm"

        # Every component must be assigned exactly once.
        for c in components:
            environment.assign_group(c, assignments[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```