## Diagnosis

- **Remaining failures:** Four end-of-game tests fail because the Dragon was not killed within 30 steps. The safety checks (starvation, invalid assignments, repeated or missing assignments) all pass, so the remaining problem is speed.
- **Attack gaps:** Warriors return to the Village at `steps_since_meal >= 3`, and most of them leave and come back together. This leaves some steps with no attacker, and the Dragon regenerates 5 HP on those steps.
- **Early warrior exits:** Cave warriors return after 3 steps, which wastes travel time. A round trip (village, cave, village) takes about 6 steps, so an earlier exit means more trips per attack.

## Changes

1. **Longer cave stays.** Cave warriors return only at `steps_since_meal >= 4`. That still leaves one step of margin before the 6-step starvation limit, because the return trip takes one step and the meal happens on arrival.
2. **Rotating attackers.** Warriors that have just eaten and are healthy go to the Cave, while warriors that are hungry eat in the Village. Because the two groups are out of phase, there is usually at least one attacker per step, which prevents regeneration.
3. **Warriors-first spawning from surplus farmers.** Two farmers beyond the minimum of two farming farmers form the spawn pair whenever spare wheat covers a warrior. Warriors are pulled only when no surplus farmers exist.
4. **Unchanged safety rules.** The single assignment map, the meal priority, and the next-step wheat reserve remain.

I could not run the simulator, so the effect on win rate is unverified. The thresholds are estimates from the game description, and they may need tuning against the simulator results.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors rotate between Village (eat) and Cave (attack) so that at least
    one warrior attacks almost every step, which prevents Dragon regeneration.
    Two farmers always keep farming for wheat income. Surplus farmers spawn
    new warriors whenever spare wheat allows. Wheat is reserved for meals due
    next step, and each component is assigned exactly once.
    """

    EAT_AT = 2              # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 4      # cave warriors go home to eat at this hunger
    CAVE_MIN_HP = 1         # warriors at or below this HP go home
    MIN_FARMERS_FARMING = 2 # farmers always kept on the farm for income
    WARRIOR_COST = 12
    FARMER_COST = 10
    FEW_FARMERS = 3         # build more farmers only while we have fewer than this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        n_farmers = len(environment.farmers)

        # Single source of truth: each component maps to exactly one group.
        groups = {}

        # 1) Mandatory meals, most hungry first, limited by available wheat.
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_AT]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        unfed = hungry[len(eating):]

        for c in eating:
            groups[id(c)] = (c, "eat")
        wheat_after_meals = wheat - len(eating)

        # Unfed hungry villagers cannot eat without wheat; keep them on the farm.
        for c in unfed:
            groups[id(c)] = (c, "farm")

        # Everyone else is free this step.
        free = [c for c in components if id(c) not in groups]

        # 2) Reserve wheat for meals due next step.
        reserve = sum(1 for c in free if c.steps_since_meal >= 1)
        spare = wheat_after_meals - reserve

        free_farmers = [c for c in free if c.role == "Farmer"]

        # 3) Spawning from surplus farmers first; warriors only as a fallback.
        surplus_farmers = free_farmers[self.MIN_FARMERS_FARMING:]
        spawn_ids = set()

        if dragon_alive and spare >= self.WARRIOR_COST:
            if len(surplus_farmers) >= 2:
                pair = surplus_farmers[:2]
            elif len(free) >= 2 and len(free_farmers) < 2:
                pool = sorted(free, key=lambda c: 0 if c.role == "Farmer" else 1)
                pair = pool[:2]
            else:
                pair = []
            for c in pair:
                groups[id(c)] = (c, "spawn warrior")
                spawn_ids.add(id(c))
        elif n_farmers < self.FEW_FARMERS and spare >= self.FARMER_COST:
            if len(surplus_farmers) >= 2:
                for c in surplus_farmers[:2]:
                    groups[id(c)] = (c, "spawn farmer")
                    spawn_ids.add(id(c))

        # 4) Remaining free villagers: fed, healthy warriors attack; others farm.
        for c in free:
            if id(c) in groups:
                continue
            if (c.role == "Warrior" and dragon_alive
                    and c.hp > self.CAVE_MIN_HP
                    and c.steps_since_meal < self.EAT_AT):
                groups[id(c)] = (c, "cave")
            else:
                groups[id(c)] = (c, "farm")

        for c, group in groups.values():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        groups = {}
        for c in components:
            if c.role == "Farmer":
                groups[id(c)] = (c, "village")
            elif c.hp <= self.CAVE_MIN_HP or c.steps_since_meal >= self.CAVE_RETURN_AT:
                groups[id(c)] = (c, "village")
            else:
                groups[id(c)] = (c, "attack")

        for c, group in groups.values():
            environment.assign_group(c, group)
```