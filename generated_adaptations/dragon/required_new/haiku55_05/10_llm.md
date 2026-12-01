## Revised strategy: "Conservative Reserve"

The last run failed on two wheat-safety checks. Wheat dropped to 0 or 1 while two or more villagers still needed a meal, so someone starved. The reserve in the previous version only counted villagers in the Village who were not already eating, and it ignored the production of farmers and the meals due for Cave villagers returning next step. The spawn and sortie gates used that incomplete count.

This revision changes the logic as follows:

1. **Full meal-demand count.** The reserve is the number of villagers who will need a meal next step: every Village villager not already assigned to "eat" with `steps_since_meal >= 2`, plus every Cave villager with `steps_since_meal >= 2`, since they will return to eat.
2. **Gates use the full reserve.** A warrior spawn or a sortie to the Cave happens only if the wheat left afterward covers that full demand. Eating always has priority, so starvation risk from spending is removed.
3. **Eat threshold kept at 3, with a stricter fallback.** A villager that reaches 4 steps without food is fed first, which leaves a margin before the 6-step limit even when wheat is short.
4. **Attack pressure kept.** Warriors attack from the Cave whenever they are fed. Farmers join from step 12 onward, as in the previous version, to keep the Dragon from regenerating.

The starvation and wheat-shortage checks should pass because spending is now bounded by the full next-step demand. The win rate depends on how often the wheat gates block sorties, so I could not verify the simulation result here. The trade-off is that a more conservative reserve may delay some warrior spawns and sorties.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat once a villager has gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 3
    # Cave: return home to eat at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 4
    # Steps without food at which a villager will need a meal next step
    SOON_THRESHOLD = 2
    WARRIOR_COST = 12
    # No new spawns after this step
    LAST_SPAWN_STEP = 20
    # From this step on, farmers join the attack as well
    ALL_IN_STEP = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _next_step_demand(self, village_comps, cave_comps, decision):
        # Wheat needed next step: every villager who will need a meal and is not
        # already eating this step, in the Village or returning from the Cave
        count = 0
        for i, c in enumerate(village_comps):
            if decision[i] != "eat" and c.steps_since_meal >= self.SOON_THRESHOLD:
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

        cave_comps = [c for c in list(environment.warriors) + list(environment.farmers)
                      if c.location == "Cave"]

        # 1. Feed: most-starved first, limited by the wheat available
        budget = wheat
        order = sorted(range(n), key=lambda i: -comps[i].steps_since_meal)
        for i in order:
            if comps[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and budget >= 1:
                decision[i] = "eat"
                budget -= 1

        # 2. Spawn a warrior from two idle farmers only if the wheat left
        #    still covers every meal due next step
        if dragon_alive and step < self.LAST_SPAWN_STEP:
            spawners = [i for i in range(n)
                        if decision[i] is None and comps[i].role == "Farmer"]
            if len(spawners) >= 2:
                demand = self._next_step_demand(comps, cave_comps, decision)
                if budget - self.WARRIOR_COST >= demand:
                    decision[spawners[0]] = "spawn warrior"
                    decision[spawners[1]] = "spawn warrior"
                    budget -= self.WARRIOR_COST

        # 3. Send fresh (recently fed) attackers to the Cave, only if the wheat
        #    left still covers the next step's meal demand
        if dragon_alive:
            for i in range(n):
                if decision[i] is not None:
                    continue
                c = comps[i]
                if c.steps_since_meal <= 1 and (c.role == "Warrior" or all_in):
                    demand = self._next_step_demand(comps, cave_comps, decision)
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