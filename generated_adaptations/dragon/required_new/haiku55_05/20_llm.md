## Diagnosis

The last change made the win rate worse (33%, down from 67%), and the same three "not killed by step 30" tests still fail. Two likely causes:

1. **Farmers are sent to the Cave too early.** Farmers produce wheat, and each one that leaves stops producing it. Their wheat loss shrinks the budget that the demand gate checks, so later sorties and spawns are blocked.
2. **Attackers are lost to the Dragon's counterattack.** Farmers have only 4 HP and are the first to die when the Dragon hits the Cave.

## Revised strategy: "Warriors Strike, Farmers Feed, Spawn Early"

Warriors are the damage source, and farmers are the wheat source. The changes:

1. **Farmers stay on the farm until the final stretch.** They join the attack only from step 16 onward, when wheat no longer matters for future spawns.
2. **Spawn warriors earlier.** The spawn cutoff moves to step 16 so that the spawns happen before the farmers are needed for the late push. Each spawn requires two idle farmers and the wheat gate.
3. **Warriors leave as soon as they are fed.** The sortie rule still uses the demand gate, so starvation protection is unchanged.
4. **Wheat-safety gate unchanged.** The meal, spawn, and sortie checks are the same as in the version that passed the wheat tests, so the starvation tests should keep passing.

I have not run the tests or the simulation. The thresholds (16 and 18) are estimates, and I expect the win rate to depend on how many warriors the wheat can support.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat once a villager has gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 4
    # Cave: return home at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 4
    # Steps without food at which a villager is counted as needing a meal soon
    DEMAND_THRESHOLD = 3
    # Villagers may leave for the Cave at this many steps or fewer without food
    SORTIE_MAX_HUNGER = 1
    # From this step on, fresh farmers join the attack (if wheat allows)
    FARMER_SORTIE_STEP = 16
    # Last step at which a new warrior is spawned
    LAST_SPAWN_STEP = 16
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _demand(self, village_comps, cave_comps, decision):
        # Villagers who will need a meal within about a step and are not eating now
        count = 0
        for i, c in enumerate(village_comps):
            if decision[i] != "eat" and c.steps_since_meal >= self.DEMAND_THRESHOLD:
                count += 1
        for c in cave_comps:
            if c.steps_since_meal >= self.DEMAND_THRESHOLD:
                count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        n = len(comps)
        decision = [None] * n

        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        cave_comps = [c for c in list(environment.warriors) + list(environment.farmers)
                      if c.location == "Cave"]

        # 1. Feed first: most-starved villagers, limited by the wheat on hand
        budget = wheat
        for i in sorted(range(n), key=lambda i: -comps[i].steps_since_meal):
            if comps[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and budget >= 1:
                decision[i] = "eat"
                budget -= 1

        # 2. Spawn a warrior from two idle farmers if the wheat left covers next step's meals
        if dragon_alive and step <= self.LAST_SPAWN_STEP:
            spawners = [i for i in range(n)
                        if decision[i] is None and comps[i].role == "Farmer"]
            if len(spawners) >= 2:
                demand = self._demand(comps, cave_comps, decision)
                if budget - self.WARRIOR_COST >= demand:
                    decision[spawners[0]] = "spawn warrior"
                    decision[spawners[1]] = "spawn warrior"
                    budget -= self.WARRIOR_COST

        # 3. Sorties: fresh warriors always when the gate allows; fresh farmers
        #    only from FARMER_SORTIE_STEP on
        if dragon_alive:
            candidates = [i for i in range(n)
                          if decision[i] is None
                          and comps[i].steps_since_meal <= self.SORTIE_MAX_HUNGER]
            candidates.sort(key=lambda i: 0 if comps[i].role == "Warrior" else 1)
            for i in candidates:
                if comps[i].role == "Farmer" and step < self.FARMER_SORTIE_STEP:
                    continue
                demand = self._demand(comps, cave_comps, decision)
                if budget >= demand:
                    decision[i] = "cave"

        # 4. Everyone else works the farm (produces the wheat)
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i, c in enumerate(comps):
            environment.assign_group(c, decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0

        for c in components:
            # Hungry: go home to eat
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            # Dragon dead: the game is over, hold position
            elif not dragon_alive:
                environment.assign_group(c, "cave")
            # Otherwise attack
            else:
                environment.assign_group(c, "attack")
```