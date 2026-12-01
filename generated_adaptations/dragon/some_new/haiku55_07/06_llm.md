## Revised strategy: faster warrior buildup and farmer spawners

The 67% win rate and 26-step average show the Dragon is still killed too slowly. Two changes address this:

1. **Warriors are the priority purchase.** Warriors deal 3 damage per attack versus 1 for farmers, so the wheat goes to warriors first (target 8). Farmers are used only for the early economy and as spawners.
2. **Farmers are spawners, not warriors.** Spawners sit out one step, and a farmer is less useful than a warrior in the Cave. Farmers are the preferred spawners, which keeps warriors attacking.

Other changes:
- **Farmers join the attack earlier** (step 10 onward, or whenever the Dragon is low), since the Dragon must be killed within 30 steps and regenerates 5 HP per idle step.
- **Wheat reserve kept.** The next step's meals are still reserved before any spawning, so nobody starves.
- **Safe starvation margins.** Villagers eat at 2 steps without food and return from the Cave at 3, so the 6-step limit is never reached.
- **Every villager is assigned exactly once** through a single dictionary.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-focused attack strategy.

    - Meals come first; a wheat reserve covers the meals due next step.
    - Spawning prioritises Warriors (3 damage each) up to a target count.
      Farmers are the preferred spawners, so Warriors keep attacking.
    - Early on, a few Farmers are spawned to grow the wheat economy.
    - Fed Warriors attack from the start. Fed Farmers join the attack from
      step 10, or earlier if the Dragon is already badly hurt.
    - Villagers in the Cave return at 3 steps without food.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 2
    CAVE_RETURN_AT = 3
    FARMER_COST = 10
    WARRIOR_COST = 12
    TARGET_FARMERS = 3
    TARGET_WARRIORS = 8
    EARLY_FARMER_STEP = 6
    FARMERS_ATTACK_STEP = 10
    MIN_STEPS_LEFT_SPAWN = 6

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step
        all_villagers = list(environment.warriors) + list(environment.farmers)
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        dragon_hp = environment.dragon.hp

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

        # 3) Spawning. Spawners must be fed and not eating this step.
        fed_free = [c for c in unassigned if c.steps_since_meal <= 1]
        spawn_group = None
        if len(fed_free) >= 2 and steps_left >= self.MIN_STEPS_LEFT_SPAWN:
            if n_warriors < self.TARGET_WARRIORS and avail >= self.WARRIOR_COST:
                spawn_group = "spawn warrior"
            elif (step <= self.EARLY_FARMER_STEP and n_farmers < self.TARGET_FARMERS
                  and avail >= self.FARMER_COST):
                spawn_group = "spawn farmer"

        if spawn_group is not None:
            # Farmers are the preferred spawners; Warriors keep attacking.
            pool = sorted(fed_free, key=lambda c: 0 if c.role == "Farmer" else 1)
            for c in pool[:2]:
                assign[id(c)] = spawn_group

        # 4) Attackers and farmers.
        late = step >= self.FARMERS_ATTACK_STEP or dragon_hp <= 40
        for c in comps:
            if id(c) in assign:
                continue
            fed = c.steps_since_meal <= 1
            if fed and (c.role == "Warrior" or late):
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