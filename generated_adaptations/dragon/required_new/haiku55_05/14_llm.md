## Revised strategy: "Rotating Strike Cycle"

The wheat-safety tests pass now, but the Dragon survives past step 30 in every game. The bottleneck is damage throughput, and the previous version starved it in two ways:

1. **Attackers were sent out too rarely.** The sortie rule only let villagers leave when they had 0 or 1 steps without food, so warriors often sat in the Village waiting for a narrow window.
2. **Attackers came home too early.** Villagers returned at 3 steps without food, which left them only about 2 attack steps per cycle.

The revision changes the attack rotation:

1. **Longer Cave stays.** A villager in the Cave keeps attacking until it reaches 4 steps without food, then returns. It is fed at the Village threshold, so the 6-step starvation limit still holds.
2. **Earlier sorties.** Villagers with up to 2 steps without food may leave for the Cave, so they arrive with enough counter left to attack for several steps.
3. **Farmers attack from the start.** Farmers deal 1 damage per attack and help block the Dragon's 5 HP regeneration. They are sent to the Cave when the wheat reserve allows, and they keep farming otherwise.
4. **Reserve gate kept.** Every sortie and spawn still has to leave enough wheat for the meals due next step, so the wheat-safety tests should keep passing.

I could not run the simulation, so the win rate is an estimate. The main risk is that the Dragon's counterattack (40% chance of 1 damage to every villager in the Cave, 20% chance of eating one) kills more attackers under this rotation. If the win rate stays at 0%, the next thing to examine is the cycle length.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed a villager once it has gone this many steps without a meal
    EAT_THRESHOLD_VILLAGE = 2
    # Village: a villager with at most this many steps without food may leave for the Cave
    SORTIE_MAX_HUNGER = 2
    # Cave: return home to eat at this many steps without a meal
    RETURN_THRESHOLD_CAVE = 4
    WARRIOR_COST = 12
    # No new spawns after this step
    LAST_SPAWN_STEP = 20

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

        # 3. Sorties: warriors first, then farmers. A villager leaves for the Cave
        #    only if the wheat left still covers the next step's meal demand
        if dragon_alive:
            candidates = [i for i in range(n) if decision[i] is None
                          and comps[i].steps_since_meal <= self.SORTIE_MAX_HUNGER]
            candidates.sort(key=lambda i: 0 if comps[i].role == "Warrior" else 1)
            for i in candidates:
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

        for c in components:
            # Hungry: go home to eat
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            # Dragon dead: the game is over, hold position
            elif not dragon_alive:
                environment.assign_group(c, "cave")
            # Everyone in the Cave attacks while they can
            else:
                environment.assign_group(c, "attack")
```