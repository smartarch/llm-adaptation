## Revised strategy: "Feed First, Spawn Early, All-In Late"

The test failures came from wheat accounting. The previous version sent villagers to "eat" without checking whether enough wheat remained, so the environment rejected those assignments. Those rejected villagers were then left unassigned, which caused the "not assigned" failures. Starvation followed because the strategy spent all its wheat on spawns and never kept a reserve.

The win rate was 0% because the Dragon was never reached in time. Warriors were sent to the Cave only when they were just fed, and the strategy did not spawn enough warriors early.

The new strategy works as follows:

1. **Feed first, from a single wheat budget.** Villagers in the Village with `steps_since_meal >= 2` eat, most-starved first. Each meal is subtracted from a running budget, so no eat assignment can exceed the available wheat.
2. **Spawn warriors early.** While the step is before 20 and the Dragon is alive, two idle farmers are placed in "spawn warrior" if the budget still covers 12 wheat plus a reserve for the meals due next step. Warriors deal 3 damage per attack, so an early warrior pays back its cost over the remaining steps.
3. **Attack with fresh warriors.** Warriors with `steps_since_meal <= 1` go to the Cave. In the Cave they attack until they reach 4 steps without eating, then return to eat, which keeps them below the 6-step starvation limit.
4. **Farmers stay on the farm** until the all-in step (18) or until no warriors remain, when they join the attack to finish the Dragon before the 30-step limit.
5. **Complete, single assignment.** Every component receives exactly one group through an index-based decision list, with the default "farm" as the fallback, so no component is skipped or double-assigned.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed villagers that have gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 2
    # Cave: return to the village to eat at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 4
    WARRIOR_COST = 12
    # No new spawns after this step (too little time left to benefit)
    LAST_SPAWN_STEP = 20
    # From this step on, farmers join the attack as well
    ALL_IN_STEP = 18
    # Wheat kept back for meals due next step
    SPAWN_RESERVE_MIN = 0

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        n = len(comps)
        decision = [None] * n

        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        warriors_alive = len(environment.warriors) > 0
        all_in = step >= self.ALL_IN_STEP or not warriors_alive

        # 1. Feed: most-starved villagers first, limited by available wheat
        budget = wheat
        order = sorted(range(n), key=lambda i: -comps[i].steps_since_meal)
        for i in order:
            if comps[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and budget >= 1:
                decision[i] = "eat"
                budget -= 1

        # 2. Spawn a warrior from two idle farmers if wheat allows,
        #    keeping a reserve for meals due next step
        if dragon_alive and step < self.LAST_SPAWN_STEP:
            reserve = sum(
                1 for i in range(n)
                if decision[i] is None and comps[i].steps_since_meal >= 1
            )
            reserve = max(reserve, self.SPAWN_RESERVE_MIN)
            if budget - self.WARRIOR_COST >= reserve:
                spawners = [
                    i for i in range(n)
                    if decision[i] is None and comps[i].role == "Farmer"
                ]
                if len(spawners) >= 2:
                    decision[spawners[0]] = "spawn warrior"
                    decision[spawners[1]] = "spawn warrior"
                    budget -= self.WARRIOR_COST

        # 3. Send fresh (recently fed) attackers to the Cave
        if dragon_alive:
            for i in range(n):
                if decision[i] is not None:
                    continue
                c = comps[i]
                if c.steps_since_meal <= 1 and (c.role == "Warrior" or all_in):
                    decision[i] = "cave"

        # 4. Everyone else works the farm
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        # Every component is assigned exactly once
        for i, c in enumerate(comps):
            environment.assign_group(c, decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        warriors_alive = len(environment.warriors) > 0
        all_in = step >= self.ALL_IN_STEP or not warriors_alive

        for c in components:
            # Starving villagers must go home to eat
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            # Dragon dead: game is over, hold position
            elif not dragon_alive:
                environment.assign_group(c, "cave")
            # Warriors always attack; farmers attack only when all-in
            elif c.role == "Warrior" or all_in:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```