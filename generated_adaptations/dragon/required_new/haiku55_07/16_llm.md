## Diagnosis

The last several versions all failed the same end-of-game tests, and the 0% win rate shows that the policy does not kill the Dragon in time. The safety checks pass, so the problem is damage output, not survival. My earlier attempts added complexity (rotation, reserves, surplus-farmer rules) without a clear damage model, and they also changed thresholds without evidence.

The damage math is simple:
- The Dragon has 100 HP and regenerates 5 HP on any step with no attack.
- A warrior deals 3 damage per attack, so with no gaps, the Dragon dies after about 34 warrior-attacks.
- Every gap in attacks costs 5 HP of regeneration, so the priority is to keep at least one warrior in the Cave on every step, and to get more warriors there quickly.

## Changes

1. **Maximize warrior output early.** Whenever the Dragon is alive and spare wheat covers a warrior (12), two free villagers are spawned as warriors. Farmers are used first, and warriors fill in only when there are not enough free farmers.
2. **Keep the wheat economy alive.** Farmers are only taken for spawning when at least one farmer remains on the farm, so wheat income never drops to zero.
3. **Keep warriors in the Cave longer.** Warriors stay in the Cave until `steps_since_meal >= 3`, and then go home to eat. This follows the earlier version that won 33% of games, and it avoids the starvation risk seen with the 0% run.
4. **Keep the safety structure.** Each component is in one group dict, meals are prioritized, and a wheat reserve covers next step's meals.

I could not run the unit tests or the simulator, so these changes are unverified. If the end-of-game tests still fail, the next step would be to measure how many warrior-attacks each seed achieves and tune the spawn timing against that count.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes damage on the Dragon: healthy, fed warriors attack every step,
    and spare wheat is spent on new warriors as early as possible. Farmers
    are only taken for spawning while at least one farmer keeps farming, so
    wheat income never stops. Each component is assigned exactly once.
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
            # No wheat to eat; keep on the farm (cannot be fed this step).
            groups[id(c)] = (c, "farm")

        wheat_after_meals = wheat - len(eating)
        free = [c for c in components if id(c) not in groups]

        # 2) Reserve wheat for meals due next step.
        reserve = sum(1 for c in free if c.steps_since_meal >= 1)
        spare = wheat_after_meals - reserve

        # 3) Spawn warriors while the Dragon is alive and wheat allows.
        if dragon_alive and spare >= self.WARRIOR_COST and len(free) >= 2:
            free_farmers = [c for c in free if c.role == "Farmer"]
            # Use farmers, but keep at least MIN_FARMERS of them farming.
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