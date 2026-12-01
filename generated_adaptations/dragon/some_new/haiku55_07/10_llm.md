## Revised strategy: longer cave stays, all-in warrior damage, and every villager assigned once

The last run lost every game, so the Dragon is not dying within 30 steps. The current design wastes too many attack steps: villagers return to the Village after 3 steps without food, and farmers spend most of the game producing wheat instead of attacking. This version changes three things.

1. **Longer cave stays.** Villagers stay in the Cave until they reach 4 steps without food, then return. Starvation starts at 6 steps, so they still arrive in the Village with a margin of about one step. The return step is also covered by the wheat reserve, so the meal is guaranteed.

2. **Warriors attack continuously, farmers join late.** Fed Warriors always attack. Fed Farmers stay on the farm until step 10, then join the attack. Before that, they are the preferred spawners, so Warriors keep hitting the Dragon.

3. **Spawning in pairs with a wheat reserve.** Spare fed villagers are grouped in pairs. Each pair spawns a Warrior whenever wheat remains after this step's meals and the reserve for next step's meals. Spawning stops only when fewer than 3 steps remain, since a new Warrior would not reach the Cave in time.

Every villager is assigned exactly once through a single dictionary, and no group is skipped.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Fast-kill strategy.

    - Meals come first. A wheat reserve covers the meals due next step.
    - Spare fed villagers are paired; each pair spawns a Warrior while wheat allows.
      Farmers are preferred spawners so that Warriors keep attacking.
    - Fed Warriors attack every step. Fed Farmers farm until step 10, then attack.
    - Cave villagers stay until 4 steps without food, then return to eat
      (starvation only starts at 6 steps).
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 2
    CAVE_RETURN_AT = 4
    FARMER_ATTACK_STEP = 10
    FARMER_COST = 10
    WARRIOR_COST = 12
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

        # 2) Reserve wheat for meals due next step.
        unassigned = [c for c in comps if id(c) not in assign]
        reserve = sum(1 for c in unassigned if c.steps_since_meal >= 1)
        reserve += sum(
            1 for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal >= self.CAVE_RETURN_AT - 1
        )
        avail = budget - reserve

        # 3) Spawning in pairs. Farmers are the preferred spawners.
        fed_free = [c for c in unassigned if c.steps_since_meal <= 1]
        fed_free.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        if steps_left >= self.MIN_STEPS_LEFT_SPAWN and len(fed_free) >= 2:
            # Choose the spawn type: a Warrior if affordable, otherwise a Farmer
            # when there are no villagers farming at all.
            if avail >= self.WARRIOR_COST:
                spawn_group = "spawn warrior"
                cost = self.WARRIOR_COST
            elif not any(c.role == "Farmer" for c in all_villagers) and avail >= self.FARMER_COST:
                spawn_group = "spawn farmer"
                cost = self.FARMER_COST
            else:
                spawn_group = None
                cost = None

            if spawn_group is not None:
                pairs = min(len(fed_free) // 2, int(avail // cost))
                for c in fed_free[:2 * pairs]:
                    assign[id(c)] = spawn_group

        # 4) Attackers and farmers.
        for c in comps:
            if id(c) in assign:
                continue
            fed = c.steps_since_meal <= 1
            if fed and (c.role == "Warrior" or step >= self.FARMER_ATTACK_STEP):
                assign[id(c)] = "cave"
            else:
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