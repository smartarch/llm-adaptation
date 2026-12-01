## Diagnosis

The optional failures all have the same cause. A warrior was sent to the Cave while `steps_since_meal` was 1, and the Cave logic returns it at 3. The warrior's trip then gave only one attack before it went back, so the "at least 2 attacks in the next 4 steps" hint was violated.

The current rule `steps_since_meal <= 1` sends warriors out too early in their hunger cycle. A warrior that has just eaten (`steps_since_meal == 0`) has the full attack window: it attacks at counters 1 and 2 and returns at 3. That gives at least two attacks per trip.

## Revised strategy

- **Village:** Feed hungry villagers first (unchanged). Spawning and farming are also unchanged. After launch, only warriors with `steps_since_meal == 0` (those that just ate) leave for the Cave. Other warriors stay in the Village to finish their meal cycle, and farmers keep farming.
- **Cave:** Attack while `steps_since_meal < 3`, then return to the Village to eat (unchanged). With the stricter departure rule, every trip has room for at least two attacks before the return.

This change should clear the optional-constraint violations without affecting the required constraints. Starvation stays safe because the Cave return threshold and the Village feeding threshold are unchanged.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first, then all-in strategy:
    - Feed hungry villagers first (most starved first).
    - Spawn warriors whenever wheat allows (keeping one meal per villager in reserve),
      using farmers as spawners preferentially; spawn farmers when the population is small.
    - Launch the attack once army strength (3*warriors + farmers) >= 15, or by step 16.
    - After launch, only warriors that have just eaten (steps_since_meal == 0) leave for
      the Cave, so each trip has room for at least two attacks before they must return.
    - In the cave, attack while steps_since_meal < 3, then return to the Village to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    SPAWN_WHEAT_WARRIOR = 12
    SPAWN_WHEAT_FARMER = 10
    LAUNCH_STRENGTH = 15
    LAUNCH_STEP = 16
    MAX_FARMERS_SMALL_POP = 5

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.launched = False

    def _maybe_launch(self, components, environment, step):
        if self.launched:
            return
        warriors = len(environment.warriors)
        farmers = len(environment.farmers)
        strength = 3 * warriors + farmers
        if (warriors > 0 and strength >= self.LAUNCH_STRENGTH) or step >= self.LAUNCH_STEP:
            self.launched = True

    def assign_in_village(self, components, environment, group_ids, step: int):
        self._maybe_launch(components, environment, step)

        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)

        # 1) Feed hungry villagers, most starved first
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        assigned = set()
        for c in hungry:
            if wheat >= 1:
                environment.assign_group(c, "eat")
                wheat -= 1
                assigned.add(c)

        free = [c for c in components if c not in assigned]
        # Prefer farmers as spawners (keep warriors for fighting)
        free.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        spawn_members = set()

        # 2) Spawn while wheat exceeds the one-meal-per-villager reserve
        def can_spend(cost, pop):
            return wheat - cost >= pop

        pop = total_villagers
        while len(free) - len(spawn_members) >= 2:
            avail = [c for c in free if c not in spawn_members]
            if can_spend(self.SPAWN_WHEAT_WARRIOR, pop):
                pair = avail[:2]
                for c in pair:
                    environment.assign_group(c, "spawn warrior")
                    spawn_members.add(c)
                wheat -= self.SPAWN_WHEAT_WARRIOR
                pop += 1
                continue
            if pop < self.MAX_FARMERS_SMALL_POP and can_spend(self.SPAWN_WHEAT_FARMER, pop):
                pair = avail[:2]
                for c in pair:
                    environment.assign_group(c, "spawn farmer")
                    spawn_members.add(c)
                wheat -= self.SPAWN_WHEAT_FARMER
                pop += 1
                continue
            break

        # 3) Everyone else: fresh warriors attack after launch, everyone else farms
        for c in components:
            if c in assigned or c in spawn_members:
                continue
            if self.launched and c.role == "Warrior" and c.steps_since_meal == 0:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```