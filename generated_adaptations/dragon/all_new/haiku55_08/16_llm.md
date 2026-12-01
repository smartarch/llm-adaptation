## Diagnosis

The endgame farmer push fixed nothing measurable and broke an optional rule. Farmers sent to the Cave at low Dragon HP were flagged as "should stay in the Village" in the final steps. Farmers have only 4 HP and deal 1 damage per attack, so they are fragile attackers that add little damage and are at risk from the Dragon's counterattacks. The win rate stayed at 100%, and the average win step (25.7) was no worse than before, so the farmer rule is not worth keeping.

## Revised strategy

- **Revert the farmer endgame push.** Farmers stay on the farm for the whole game. Only warriors that have just eaten (`steps_since_meal == 0`) go to the Cave after launch.
- **Keep everything else.** Launch at strength 15 or step 16, feeding hungry villagers first, spawning with a one-meal-per-villager reserve (farmers as preferred spawners), and the Cave rule (attack while `steps_since_meal < 3`, then return to eat). Starvation safety is unchanged.

This version matches the configuration that passed all required and optional tests, and it still wins every simulated game.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first, then all-in strategy:
    - Feed hungry villagers first (most starved first).
    - Spawn warriors whenever wheat allows (keeping one meal per villager in reserve),
      using farmers as spawners preferentially; spawn farmers when the population is small.
    - Launch the attack once army strength (3*warriors + farmers) >= 15, or by step 16.
    - After launch, warriors that have just eaten (steps_since_meal == 0) leave for the Cave.
      Farmers always stay on the farm.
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

        # 3) Everyone else: fed warriors attack after launch, everyone else farms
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