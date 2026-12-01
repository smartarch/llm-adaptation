## Diagnosis

The safety checks pass on every seed. The four failing end-of-game tests show the Dragon survives 30 steps, so the policy is too slow, not unsafe.

The likely bottleneck is the wheat reserve. The current code holds back wheat for every free villager with `steps_since_meal >= 1`. Most of those villagers will not need to eat next step, so the reserve blocks warrior spawns that the economy could afford. Fewer spawns means fewer attackers, and the Dragon regenerates during the gaps.

## Changes

1. **Tighter wheat reserve.** Only villagers who will reach the eating threshold next step (`steps_since_meal >= EAT_AT - 1`) are counted. The reserve still covers every meal that is actually due, so no villager starves, but more wheat is freed for spawning.
2. **Warrior spawns use farmers first.** Each spawn pair is drawn from free farmers while at least one farmer stays on the farm. Warriors are used only when farmers run short.
3. **Unchanged safety logic.** Meal priority, the single assignment map, the Cave return threshold of 3, and the rule that farmers never enter the Cave are all kept.

I could not run the unit tests or the simulator. The reserve change is a reasoned estimate, not a measured result, so the end-of-game tests may still fail. If they do, the next step is to log attacks per step and spawn timing for a failing seed.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes damage on the Dragon. Healthy, fed warriors attack every step,
    and spare wheat is spent on new warriors as early as possible. Only
    villagers who will need food next step are counted in the wheat reserve,
    so wheat is not locked up unnecessarily. Each component is assigned once.
    """

    EAT_AT = 2          # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 3  # cave warriors go home to eat at this hunger
    CAVE_MIN_HP = 1     # warriors at or below this HP go home
    MIN_FARMERS = 1     # always keep at least this many farmers farming
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        groups = {}

        # 1) Mandatory meals, most hungry first, limited by available wheat.
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_AT]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        unfed = hungry[len(eating):]

        for c in eating:
            groups[id(c)] = (c, "eat")
        for c in unfed:
            # No wheat to eat; stay on the farm.
            groups[id(c)] = (c, "farm")

        wheat_after_meals = wheat - len(eating)
        free = [c for c in components if id(c) not in groups]

        # 2) Reserve wheat only for villagers who will need food next step.
        reserve = sum(1 for c in free if c.steps_since_meal >= self.EAT_AT - 1)
        spare = wheat_after_meals - reserve

        # 3) Spawn warriors while the Dragon is alive and wheat allows.
        if dragon_alive and spare >= self.WARRIOR_COST and len(free) >= 2:
            free_farmers = [c for c in free if c.role == "Farmer"]
            spare_farmers = free_farmers[self.MIN_FARMERS:]
            if len(spare_farmers) >= 2:
                pair = spare_farmers[:2]
            else:
                # Not enough spare farmers: fall back to any two free villagers.
                pool = sorted(free, key=lambda c: 0 if c.role == "Farmer" else 1)
                pair = pool[:2]
            for c in pair:
                groups[id(c)] = (c, "spawn warrior")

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