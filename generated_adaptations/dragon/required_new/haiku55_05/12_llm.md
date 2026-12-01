## Revised strategy: "Two-Step Feeding with Full Reserve"

The last run still failed the wheat-safety checks. Two causes are visible in the logs:

1. **Feeding started too late.** A villager was fed only at 3 steps without food. When wheat ran short, the villager stayed unfed and reached the 6-step limit.
2. **The reserve was too narrow.** It counted only villagers at 2+ steps without food. Villagers at 1 step were ignored, even though they would reach the feeding threshold within a step or two. Spawns and sorties could therefore spend the wheat those villagers needed.

The changes:

1. **Feed at 2 steps in the Village.** Villagers are fed earlier, so no one is close to the starvation limit when wheat is tight.
2. **Return from the Cave at 3 steps.** Cave villagers leave sooner, so their food trip finishes well before the 6-step limit.
3. **Reserve covers every villager not already fed this step.** Any villager with at least 1 step without food, in the Village or the Cave, counts toward the reserve. A spawn or sortie goes ahead only if the wheat left afterward covers all of them.
4. **Feeding keeps priority.** Meals are assigned first, most-starved first, so spending on spawns and sorties never comes out of food that someone needs now.
5. **Attack pressure kept.** Warriors attack whenever fed. Farmers join from step 12, which limits the Dragon's regeneration.

I could not run the tests or the simulation here, so I have not confirmed these changes fix the failures. The more conservative reserve will likely delay some spawns and sorties, which may lower the win rate. The 30-step limit is still the main risk, and it is not fully addressed by wheat safety alone.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed a villager once it has gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 2
    # Cave: return home to eat at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 3
    WARRIOR_COST = 12
    # No new spawns after this step
    LAST_SPAWN_STEP = 20
    # From this step on, farmers join the attack as well
    ALL_IN_STEP = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _next_step_demand(self, village_comps, cave_comps, decision):
        # Wheat needed next step: every villager not already fed this step
        # who has gone at least one step without a meal
        count = 0
        for i, c in enumerate(village_comps):
            if decision[i] != "eat" and c.steps_since_meal >= 1:
                count += 1
        for c in cave_comps:
            if c.steps_since_meal >= 1:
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

        # 1. Feed first: most-starved villagers, limited by the wheat available
        budget = wheat
        order = sorted(range(n), key=lambda i: -comps[i].steps_since_meal)
        for i in order:
            if comps[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and budget >= 1:
                decision[i] = "eat"
                budget -= 1

        # 2. Spawn a warrior from two idle farmers only if the wheat left
        #    still covers every villager who will need a meal next step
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
            # Getting hungry: go home to eat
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