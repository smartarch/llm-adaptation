## Diagnosis

- **Win rate fell to 0%:** The last change raised `CAVE_RETURN_AT` from 3 to 4. Warriors then stayed in the Cave one step longer before going home to eat, which left them closer to the 6-step starvation limit and the Dragon's counterattacks. The simulator shows that this cost every win, so I am reverting it.
- **Unit test failures:** All six end-of-game tests fail, and they fail because the Dragon survives 30 steps. The safety checks (invalid assignments, repeated or missing assignments, starvation) pass in the run that won 33% of games, so the earlier safety logic is the right base.

## Changes

1. **Revert the cave return threshold to 3.** This was the configuration that achieved 33% wins. Warriors leave the Cave after three steps without food, which keeps them well clear of the 6-step starvation limit.
2. **Keep the protected farmer economy.** Two farmers always farm, and surplus farmers form the spawn pair. Warriors are pulled from the attack pool only when no surplus farmers exist.
3. **Keep the single assignment map and wheat reserve.** These keep the invalid-assignment, repeated-assignment, and missing-assignment checks passing.

I could not run the simulator or the unit tests, so the effect of this revert on the end-of-game tests is unverified. Its main purpose is to restore the earlier 33% win rate and stop the drop to 0%. Getting the Dragon killed in all test seeds will likely need a larger change, such as spawning warriors earlier, and that is not included here.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors attack the Dragon while fed and healthy, and return to the
    Village to eat before they can starve. Two farmers always keep farming
    for wheat income. Surplus farmers form spawn pairs for new warriors;
    warriors are used for spawning only when no surplus farmers exist.
    Wheat is reserved for meals due next step, and each component is
    assigned exactly once.
    """

    EAT_AT = 2              # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 3      # cave warriors go home to eat at this hunger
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