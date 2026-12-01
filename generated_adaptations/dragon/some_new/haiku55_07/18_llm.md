## Revised strategy: build up, then commit to a burst attack

The previous versions attacked too early and too thinly. Attacking with a few warriors each step exposes the whole cave to the Dragon's counterattack (40% chance of 1 damage to everyone, 20% chance of losing a villager) for little damage. The Dragon also regenerates 5 HP per idle step, but it does not regenerate before the first attack. This version uses that:

1. **Build up first, then commit.** Before committing, warriors farm and spawn reinforcements. The strategy commits to the attack when the warriors could deal 100 damage in the remaining steps (`3 * warriors * steps_left >= dragon HP`), when the warrior target is reached, or when 12 or fewer steps remain. Once committed, it stays committed, so the cave is never left idle and the Dragon never regenerates.
2. **Cave cycles.** A warrior enters the cave only when it has eaten recently (at most 1 step without food) and returns at 4 steps without food. It attacks about twice per cycle, and the cycle keeps starvation well away from the 6-step limit. Village villagers eat at 4 steps.
3. **Spawning with a wheat projection.** Spawn pairs come from fed, idle villagers, with farmers preferred as spawners so warriors keep farming and attacking. Before spawning, the plan checks that wheat after spawning plus farm income covers next step's meals. If it doesn't, it reduces the spawns and sends cave-bound warriors to the farm until the projection holds.
4. **Lone-farmer fallback.** If the warriors are all dead after commitment, fed farmers join the attack so the Dragon does not regenerate freely.

I have not run the simulation, so the thresholds (`TARGET_WARRIORS`, `COMMIT_LEFT`, the cave cycle lengths) are reasoned estimates rather than tuned values. The starvation rules are kept with a margin of at least one step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Build-up-then-burst strategy.

    - Before committing, everyone farms except spawners; warriors are spawned
      in pairs while wheat allows (farmers preferred as spawners).
    - Commit to the attack when the warriors can deal the remaining HP in the
      remaining steps, when enough warriors exist, or late in the game.
      Once committed, the cave is kept occupied so the Dragon never regenerates.
    - Cave-bound warriors have eaten recently (<= 1 step without food); they
      return to the Village at 4 steps without food, and Village villagers eat at 4.
    - Spawns and cave trips are only allowed if projected wheat covers the
      meals due next step.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 4
    CAVE_ENTRY_MAX = 1
    CAVE_RETURN_AT = 4
    WARRIOR_COST = 12
    FARMER_COST = 10
    WARRIOR_WHEAT = 2
    FARMER_WHEAT = 5
    MIN_STEPS_LEFT_SPAWN = 4
    TARGET_WARRIORS = 8
    COMMIT_LEFT = 12
    WARRIOR_DAMAGE = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.committed = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        n_war = len(warriors)
        hp = environment.dragon.hp

        if step <= 1:
            self.committed = False  # reset for a new game

        # Commit decision (sticky once made).
        if not self.committed:
            burst_ok = n_war > 0 and self.WARRIOR_DAMAGE * n_war * steps_left >= hp
            if burst_ok or n_war >= self.TARGET_WARRIORS or steps_left <= self.COMMIT_LEFT:
                self.committed = True

        assign = {}

        # 1) Meals: hungriest first, never more than the wheat we have.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = must_eat[:max(0, int(wheat))]
        for c in eaters:
            assign[id(c)] = "eat"
        budget = wheat - len(eaters)

        # 2) Wheat needed next step: villagers who will be hungry soon,
        #    in the Village (not eating now) or in the Cave.
        village_rest = [c for c in comps if id(c) not in assign]
        cave_all = [v for v in warriors + farmers if v.location == "Cave"]
        next_need = sum(1 for c in village_rest if c.steps_since_meal >= self.EAT_AT - 1)
        next_need += sum(1 for v in cave_all if v.steps_since_meal >= self.CAVE_RETURN_AT - 1)

        # 3) Spawn candidates: fed, idle villagers in the Village. Farmers preferred.
        fed = [c for c in village_rest if c.steps_since_meal <= 2]
        fed.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        spawn_group, cost = None, None
        if steps_left >= self.MIN_STEPS_LEFT_SPAWN and len(fed) >= 2:
            if budget >= self.WARRIOR_COST:
                spawn_group, cost = "spawn warrior", self.WARRIOR_COST
            elif not farmers and budget >= self.FARMER_COST:
                spawn_group, cost = "spawn farmer", self.FARMER_COST

        max_pairs = 0
        if spawn_group:
            max_pairs = min(len(fed) // 2, int(budget // cost))

        # Cave candidates: committed warriors that are fed enough to enter.
        # If no warriors remain, committed farmers join to keep the Dragon engaged.
        def cave_candidate(c):
            if not self.committed or c.steps_since_meal > self.CAVE_ENTRY_MAX:
                return False
            return c.role == "Warrior" or n_war == 0

        def plan(pairs):
            spawners = fed[:2 * pairs] if (spawn_group and pairs > 0) else []
            sp_ids = {id(c) for c in spawners}
            rest = [c for c in village_rest if id(c) not in sp_ids]
            cave = [c for c in rest if cave_candidate(c)]
            cave_ids = {id(c) for c in cave}
            farm = [c for c in rest if id(c) not in cave_ids]
            spend = cost * pairs if spawners else 0
            while True:
                income = sum(self.FARMER_WHEAT if c.role == "Farmer" else self.WARRIOR_WHEAT
                             for c in farm)
                if budget - spend + income >= next_need:
                    return spawners, cave, farm, True
                if not cave:
                    return spawners, cave, farm, False
                farm.append(cave.pop())  # food is short: send one attacker to farm

        chosen = None
        for pairs in range(max_pairs, -1, -1):
            spawners, cave, farm, ok = plan(pairs)
            if ok:
                chosen = (spawners, cave, farm)
                break
        if chosen is None:
            spawners, cave, farm, _ = plan(0)
            chosen = ([], cave, farm)

        spawners, cave, farm = chosen
        for c in spawners:
            assign[id(c)] = spawn_group
        for c in cave:
            assign[id(c)] = "cave"
        for c in farm:
            assign[id(c)] = "farm"

        for c in comps:
            environment.assign_group(c, assign[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```