## Revised strategy: "Reserve-Gated Strike"

The last run had two problems. Spawns and attacks drained wheat to zero, so villagers starved in the next step. The Dragon also was not killed fast enough in some games.

Changes:

1. **Wheat reserve gate.** Before any spawn or any warrior leaves for the Cave, the strategy counts the meals due soon, both in the Village and in the Cave (`steps_since_meal >= 2`). Spawns and sorties happen only when the wheat left after them still covers that reserve. This stops the wheat-at-zero failures.
2. **Eat threshold of 3 in the Village.** Villagers eat once they reach 3 steps without food, with the most-starved served first. Each meal is subtracted from a running budget, so no "eat" assignment can exceed the available wheat.
3. **Cave return at 4 steps.** Cave villagers head home at 4 steps without food. With the one-step trip, they are fed well before the 6-step starvation limit.
4. **Early warrior spawning.** While the step is below 20 and the Dragon is alive, two idle farmers spawn a warrior when the reserve gate passes. Each warrior adds 3 damage per step for the rest of the fight.
5. **Warriors strike, farmers feed.** Fed warriors (`steps_since_meal <= 1`) attack from the Cave. Farmers keep farming for wheat, and join the attack only from step 18 onward or when no warriors remain, to finish the Dragon before the 30-step limit.
6. **Complete assignment.** A decision array covers every component exactly once, with "farm" as the fallback.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat once a villager has gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 3
    # Cave: return home to eat at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 4
    # Steps without food at which a villager will need a meal soon (for reserves)
    SOON_THRESHOLD = 2
    WARRIOR_COST = 12
    # No new spawns after this step (too little time left to benefit)
    LAST_SPAWN_STEP = 20
    # From this step on, farmers join the attack as well
    ALL_IN_STEP = 18

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _reserve_needed(self, village_comps, cave_comps, decision):
        # Meals that will be due next step, which wheat must cover
        count = 0
        for i, c in enumerate(village_comps):
            if decision[i] is None and c.steps_since_meal >= self.SOON_THRESHOLD:
                count += 1
        for c in cave_comps:
            if c.steps_since_meal >= self.SOON_THRESHOLD:
                count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        n = len(comps)
        decision = [None] * n

        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        warriors_alive = len(environment.warriors) > 0
        all_in = step >= self.ALL_IN_STEP or not warriors_alive

        # 1. Feed: most-starved first, limited by the wheat available
        budget = wheat
        order = sorted(range(n), key=lambda i: -comps[i].steps_since_meal)
        for i in order:
            if comps[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and budget >= 1:
                decision[i] = "eat"
                budget -= 1

        # Cave villagers that will return next step also need food soon
        cave_comps = [c for c in environment.warriors + environment.farmers
                      if c.location == "Cave"]

        # 2. Spawn a warrior from two idle farmers only if wheat stays above the reserve
        if dragon_alive and step < self.LAST_SPAWN_STEP:
            spawners = [i for i in range(n)
                        if decision[i] is None and comps[i].role == "Farmer"]
            if len(spawners) >= 2:
                reserve = self._reserve_needed(comps, cave_comps, decision)
                if budget - self.WARRIOR_COST >= reserve:
                    decision[spawners[0]] = "spawn warrior"
                    decision[spawners[1]] = "spawn warrior"
                    budget -= self.WARRIOR_COST

        # 3. Send fresh (recently fed) attackers to the Cave, if wheat covers the reserve
        if dragon_alive:
            reserve = self._reserve_needed(comps, cave_comps, decision)
            for i in range(n):
                if decision[i] is not None:
                    continue
                c = comps[i]
                if c.steps_since_meal <= 1 and (c.role == "Warrior" or all_in):
                    if budget >= reserve:
                        decision[i] = "cave"

        # 4. Everyone else works the farm (produces the wheat)
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i, c in enumerate(comps):
            environment.assign_group(c, decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        warriors_alive = len(environment.warriors) > 0
        all_in = step >= self.ALL_IN_STEP or not warriors_alive

        for c in components:
            # Starving soon: go home to eat
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            # Dragon dead: the game is over, hold position
            elif not dragon_alive:
                environment.assign_group(c, "cave")
            # Warriors always attack; farmers attack only when all-in
            elif c.role == "Warrior" or all_in:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```