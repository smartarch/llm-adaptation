## Revised strategy: plan spawns against projected wheat

The last failures show that wheat ran out. Spawning spent the wheat that next step's meals needed, and farmers were sent to the Cave, so farm income dropped too. This version plans each step's spawns against the wheat the next step will need.

1. **Project wheat before spawning.** The framework checks wheat after meals, spawning, and farming. So the plan counts projected farm income (5 per farming Farmer, 2 per farming Warrior) and checks that `budget - spawn cost + farm income >= next step's meals`.
2. **Largest feasible spawn.** The code tries the most spawn pairs first and steps down until the projection holds.
3. **Attackers yield to food.** If even zero spawns leave wheat short, fed Cave-bound villagers are moved to the farm one at a time until the projection is met. Starvation loses the game, so food takes priority over damage in those steps.
4. **Unchanged safety rules.** Villagers eat at 2 steps without food, and the Cave return stays at 4 (meals are guaranteed by the projection). Every villager is assigned exactly once through a single dictionary.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Fast-kill strategy with projected food safety.

    - Meals come first (hungriest first).
    - Next step's meal demand is estimated, and spawning is only allowed if
      the projected wheat after farming still covers that demand.
    - Spawns are chosen as large as the projection allows (pairs of fed,
      free villagers). Warriors are preferred; Farmers spawn only when no
      Farmer exists at all.
    - Fed Warriors attack; fed Farmers attack from step 10. If food is short,
      attackers are moved to the farm until the projection is safe.
    - Villagers in the Cave return after 4 steps without food.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 2
    CAVE_RETURN_AT = 4
    FARMER_ATTACK_STEP = 10
    FARMER_COST = 10
    WARRIOR_COST = 12
    FARMER_WHEAT = 5
    WARRIOR_WHEAT = 2
    MIN_STEPS_LEFT_SPAWN = 3

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step
        all_villagers = list(environment.warriors) + list(environment.farmers)

        assign = {}

        # 1) Meals first, hungriest first, never more than the wheat we have.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = must_eat[:max(0, int(wheat))]
        for c in eaters:
            assign[id(c)] = "eat"
        budget = wheat - len(eaters)

        # 2) Estimate next step's meal demand.
        unassigned = [c for c in comps if id(c) not in assign]
        next_need = sum(1 for c in unassigned if c.steps_since_meal >= 1)
        next_need += sum(
            1 for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal >= self.CAVE_RETURN_AT - 1
        )

        # 3) Candidate spawners: fed, not eating this step. Farmers preferred.
        fed_free = [c for c in unassigned if c.steps_since_meal <= 1]
        fed_free.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        n_farmers = len(environment.farmers)
        spawn_group, cost = None, None
        if steps_left >= self.MIN_STEPS_LEFT_SPAWN and len(fed_free) >= 2:
            if budget >= self.WARRIOR_COST:
                spawn_group, cost = "spawn warrior", self.WARRIOR_COST
            elif n_farmers == 0 and budget >= self.FARMER_COST:
                spawn_group, cost = "spawn farmer", self.FARMER_COST

        def build_plan(pairs):
            """Return (cave_list, farm_list, spawners, ok) for a given number of spawn pairs."""
            spawners = fed_free[:2 * pairs] if spawn_group else []
            rest = [c for c in unassigned if c not in spawners]
            cave = [c for c in rest
                    if c.steps_since_meal <= 1
                    and (c.role == "Warrior" or step >= self.FARMER_ATTACK_STEP)]
            farm = [c for c in rest if c not in cave]
            spend = cost * pairs if spawn_group else 0
            while True:
                income = sum(self.FARMER_WHEAT if c.role == "Farmer" else self.WARRIOR_WHEAT
                             for c in farm)
                if budget - spend + income >= next_need:
                    return cave, farm, spawners, True
                if not cave:
                    return cave, farm, spawners, False
                # Food is short: move one attacker to the farm.
                moved = cave.pop()
                farm.append(moved)

        max_pairs = len(fed_free) // 2 if spawn_group else 0
        if spawn_group and cost is not None:
            max_pairs = min(max_pairs, int(budget // cost))

        chosen = None
        for pairs in range(max_pairs, -1, -1):
            cave, farm, spawners, ok = build_plan(pairs)
            if ok:
                chosen = (cave, farm, spawners, pairs)
                break
        if chosen is None:
            cave, farm, spawners, _ = build_plan(0)
            chosen = (cave, farm, spawners, 0)

        cave, farm, spawners, pairs = chosen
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