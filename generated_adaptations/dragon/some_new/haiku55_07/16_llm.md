## Revised strategy: less frequent meals and an earlier warrior ramp

The last report shows no required-constraint failures. The only remaining failures are the "kill the Dragon" checks, so the strategy is too slow. It spends too much wheat on meals. Every villager eats whenever it has gone 2 steps without food, so meals consume about a third of the wheat per villager per step. That leaves little for spawning.

This version makes these changes:

1. **Less frequent meals.** Villagers in the Village eat when `steps_since_meal >= 4`. Since starvation begins only after 6 steps, a villager that eats at 4 never gets close to starving. This roughly halves meal spending.
2. **Cave return at 3 steps.** A Cave villager that reaches 3 steps without food returns. It arrives with about 4 steps since its last meal and eats on arrival, so it does not starve.
3. **Earlier spawning.** The spawn check counts fed villagers as those with `steps_since_meal <= 2`, which lets more spawners work each step. Warriors are the priority purchase, and Farmers spawn only when none are left.
4. **Projected wheat reserve.** Before spawning or sending attackers to the Cave, the plan checks that projected wheat after farming covers the meals due next step. If not, it sends attackers back to the farm one at a time.

Every villager is still assigned exactly once through a single dictionary. I have not run the simulation, so these parameters are a reasoned adjustment rather than a tuned result.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Fast-kill strategy with infrequent meals and an early warrior ramp.

    - Village villagers eat when they have gone 4 steps without food
      (starvation only starts after 6).
    - Cave villagers return to the Village at 3 steps without food.
    - Spare fed villagers are paired and spawn Warriors while wheat allows.
    - A projected wheat check ensures next step's meals are covered before
      any spawning or Cave attacks.
    - Fed Warriors attack; fed Farmers attack from step 10.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 4
    FED_MAX = 2              # "fed" for spawning/attacking: steps_since_meal <= FED_MAX
    CAVE_RETURN_AT = 3
    FARMER_ATTACK_STEP = 10
    FARMER_COST = 10
    WARRIOR_COST = 12
    FARMER_WHEAT = 5
    WARRIOR_WHEAT = 2
    MIN_STEPS_LEFT_SPAWN = 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step
        all_villagers = list(environment.warriors) + list(environment.farmers)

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

        # 2) Wheat needed next step: villagers who will be hungry, in the
        #    Village or in the Cave.
        unassigned = [c for c in comps if id(c) not in assign]
        next_need = sum(1 for c in unassigned if c.steps_since_meal >= self.EAT_AT - 1)
        next_need += sum(
            1 for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal >= self.CAVE_RETURN_AT - 1
        )

        # 3) Candidate spawners: fed, not eating this step. Farmers preferred.
        fed_free = [c for c in unassigned if c.steps_since_meal <= self.FED_MAX]
        fed_free.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        n_farmers = len(environment.farmers)
        spawn_group, cost = None, None
        if steps_left >= self.MIN_STEPS_LEFT_SPAWN and len(fed_free) >= 2:
            if budget >= self.WARRIOR_COST:
                spawn_group, cost = "spawn warrior", self.WARRIOR_COST
            elif n_farmers == 0 and budget >= self.FARMER_COST:
                spawn_group, cost = "spawn farmer", self.FARMER_COST

        def build_plan(pairs):
            """Return (cave, farm, spawners, ok) for a given number of spawn pairs."""
            spawners = fed_free[:2 * pairs] if spawn_group and pairs > 0 else []
            rest = [c for c in unassigned if c not in spawners]
            cave = [c for c in rest
                    if c.steps_since_meal <= self.FED_MAX
                    and (c.role == "Warrior" or step >= self.FARMER_ATTACK_STEP)]
            farm = [c for c in rest if c not in cave]
            spend = cost * pairs if spawners else 0
            while True:
                income = sum(self.FARMER_WHEAT if c.role == "Farmer" else self.WARRIOR_WHEAT
                             for c in farm)
                if budget - spend + income >= next_need:
                    return cave, farm, spawners, True
                if not cave:
                    return cave, farm, spawners, False
                farm.append(cave.pop())  # food is short: move one attacker to farm

        max_pairs = 0
        if spawn_group:
            max_pairs = min(len(fed_free) // 2, int(budget // cost))

        chosen = None
        for pairs in range(max_pairs, -1, -1):
            cave, farm, spawners, ok = build_plan(pairs)
            if ok:
                chosen = (cave, farm, spawners)
                break
        if chosen is None:
            cave, farm, _, _ = build_plan(0)
            chosen = (cave, farm, [])

        cave, farm, spawners = chosen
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