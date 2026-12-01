## Revised strategy: early farmer spawning for economy

The last report passed all required tests and reached a 100% win rate, averaging 23.3 steps. The three remaining optional failures all point to the same gap: with fewer than 5 villagers, enough wheat, and two idle farmers, the strategy should spawn a Farmer instead of farming. Early on, the farmers' wheat income is what pays for later Warriors, so I added that rule:

1. **Early farmer spawns.** If the total villager count is below 5, the budget covers a Farmer (10 wheat), and at least two fed farmers are idle in the Village, they spawn a new Farmer. The spawn pool is restricted to farmers, so no Warrior is taken off the attack.
2. **Warrior spawns otherwise.** When the early rule does not apply, the strategy spawns Warriors as before, using farmers as preferred spawners. A Farmer is spawned only if no farmers remain.
3. **Same safety checks.** The wheat projection still covers next step's meals before any spawn or Cave trip is allowed. Villagers still eat at 4 steps without food, and Cave villagers still return at 4. Every villager is assigned exactly once.

The commit logic is unchanged, so the required tests that passed before should still pass. I have not run the simulation, so the effect on the win time is an estimate.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Build-up-then-burst strategy with early farmer economy.

    - Early game (fewer than 5 villagers): two idle, fed Farmers spawn a new
      Farmer when wheat allows, to grow the wheat economy.
    - Otherwise, spare fed villagers are paired and spawn Warriors while wheat
      allows (Farmers preferred as spawners so Warriors keep attacking).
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
    EARLY_TOTAL = 5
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
        n_farm = len(farmers)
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

        # 3) Spawn candidates: fed, idle villagers in the Village.
        fed = [c for c in village_rest if c.steps_since_meal <= 2]
        fed.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        fed_farmers = [c for c in fed if c.role == "Farmer"]

        spawn_group, cost, pool = None, None, []
        if steps_left >= self.MIN_STEPS_LEFT_SPAWN:
            if (n_war + n_farm) < self.EARLY_TOTAL and budget >= self.FARMER_COST \
                    and len(fed_farmers) >= 2:
                # Early economy: two idle farmers make a new farmer.
                spawn_group, cost, pool = "spawn farmer", self.FARMER_COST, fed_farmers
            elif len(fed) >= 2 and budget >= self.WARRIOR_COST:
                spawn_group, cost, pool = "spawn warrior", self.WARRIOR_COST, fed
            elif len(fed) >= 2 and n_farm == 0 and budget >= self.FARMER_COST:
                spawn_group, cost, pool = "spawn farmer", self.FARMER_COST, fed

        max_pairs = 0
        if spawn_group:
            max_pairs = min(len(pool) // 2, int(budget // cost))

        # Cave candidates: committed warriors that are fed enough to enter.
        # If no warriors remain, committed farmers join to keep the Dragon engaged.
        def cave_candidate(c):
            if not self.committed or c.steps_since_meal > self.CAVE_ENTRY_MAX:
                return False
            return c.role == "Warrior" or n_war == 0

        def plan(pairs):
            spawners = pool[:2 * pairs] if (spawn_group and pairs > 0) else []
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