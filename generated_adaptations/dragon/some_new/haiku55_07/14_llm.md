## Revised strategy: earlier Cave returns and a forced-meal reserve

The last run still had wheat hit zero (Margaret starved at step 22). The projection counted only villagers who were already hungry, and it ignored villagers who would become hungry within the next step or two. Cave villagers also returned at 4 steps, which left them arriving in the Village with very little margin.

This version makes three changes.

1. **Earlier Cave returns.** Villagers in the Cave go back to the Village at 3 steps without food instead of 4. They arrive with 4 or 5 steps since their last meal, which keeps a full step of margin before the 6-step starvation limit.

2. **Forced-meal reserve.** The projection now reserves wheat for every villager who will need food within the next two steps. That includes all Village villagers who are not eating this step, and Cave villagers at 2 or more steps without food, since they will return hungry. Spawning and Cave attacks are allowed only when the projected wheat after farming covers this reserve.

3. **Starvation-first ordering.** Villagers at 4 or more steps without food are always fed first, even if the eat list has to be cut to the available wheat.

Spawning still prefers pairs of fed villagers with Farmers as spawners, and attackers are moved back to the farm one at a time when food is short. Every villager is assigned exactly once through a single dictionary.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Fast-kill strategy with a forced-meal wheat reserve.

    - Hungriest villagers eat first.
    - Wheat reserved for villagers who will need food within two steps
      (Village villagers not eating now, and Cave villagers at >= 2 steps).
    - Spawning (pairs of fed villagers) is only done if the projected wheat
      after farming covers that reserve.
    - Fed Warriors attack; fed Farmers attack from step 10. If food is short,
      attackers are moved to the farm one at a time.
    - Cave villagers return to the Village at 3 steps without food.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 2
    CAVE_RETURN_AT = 3
    CAVE_RESERVE_AT = 2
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

        # 1) Meals first, hungriest first, never more than the wheat we have.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = must_eat[:max(0, int(wheat))]
        for c in eaters:
            assign[id(c)] = "eat"
        budget = wheat - len(eaters)

        # 2) Wheat needed within the next two steps.
        unassigned = [c for c in comps if id(c) not in assign]
        next_need = len(unassigned)
        next_need += sum(
            1 for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal >= self.CAVE_RESERVE_AT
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
            """Return (cave, farm, spawners, ok) for a given number of spawn pairs."""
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
                # Spawned villagers and Cave attackers also become hungry soon.
                if budget - spend + income >= next_need - len(spawners) + len(spawners):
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
            cave, farm, spawners, _ = build_plan(0)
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