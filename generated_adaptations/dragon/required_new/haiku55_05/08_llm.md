## Revised strategy: "Earlier All-In"

The last run passed every validity and starvation test. The remaining failures are the end-of-game checks, which means the Dragon survived past step 30 in some games. The bottleneck is damage throughput, not wheat safety, so this revision keeps the same wheat-safety logic and changes how aggressively the fight is pressed:

1. **Farmers join the fight earlier.** The all-in step moves from 18 to 12. Fed farmers attack from step 12 on, which adds about 1 damage per farmer per step during the window when the Dragon can still be finished in time.
2. **Wheat reserve gate kept.** Spawns and sorties still happen only when the wheat left covers the meals due next step, so the starvation and wheat-at-zero failures from earlier runs do not come back.
3. **Earlier warrior spawning.** Warrior spawns continue until step 20, as before. Every warrior added early contributes 3 damage per step for the rest of the fight.
4. **Rotation keeps warriors fed.** Cave villagers return at 4 steps without food and re-enter the Cave once fed, so no villager reaches the 6-step starvation limit.
5. **Complete assignment.** Each component receives exactly one group, with "farm" as the fallback.

I could not run the simulation, so the effect of the earlier all-in is an estimate. The change trades some wheat income for faster damage, and the reserve gate is what keeps that trade from causing starvation.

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
    # From this step on, farmers join the attack as well (was 18)
    ALL_IN_STEP = 12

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
            # Warriors always attack; farmers attack once all-in
            elif c.role == "Warrior" or all_in:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```