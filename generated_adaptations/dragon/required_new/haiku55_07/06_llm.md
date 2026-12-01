## Diagnosis

- **Repeated assignment (`no_initial_warriors`):** A hungry villager who could not be fed was added to `unfed`, but it was still in `free` because `free` was computed as "not in `eating_ids`". It was therefore assigned twice, once as "farm" from `unfed` and again from `free`.
- **Win rate (67%, 26 steps on average):** The remaining losses come from the Dragon regenerating during gaps in attacks and from warriors being pulled out of the Cave too early. Fewer, earlier warrior spawns also slow the damage ramp.
- **Failing end-of-game test (`seed=3`):** This is a loss, so the Dragon was not killed. It is the same underlying problem as the win rate.

## Changes

1. **Single assignment map.** Every component is stored once in a dict keyed by its identity. Each component is placed in exactly one group, and the dict is written to the environment at the end. Repeats are no longer possible.
2. **Faster warrior production.** Warriors are the damage source, so the spawn rule now prefers warriors whenever the Dragon is alive and the reserve is covered. Farmer spawning happens only while the farmer count is very low.
3. **Continuous pressure on the Dragon.** Warriors attack whenever they are fed and healthy. Cave warriors return home at `steps_since_meal >= 3` to stay within the starvation limit, but do not leave earlier than needed, which keeps the Dragon from regenerating.
4. **Stable hunger handling.** Hungry villagers that cannot be fed are placed in "farm" through the same map, so they are never double-counted.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors strike the Dragon whenever they are healthy and fed.
    Farmers keep the wheat economy going. Wheat is reserved for meals that
    are due next step, so nobody starves and no assignment is invalid.
    Each component is recorded exactly once in a single assignment map.
    """

    EAT_AT = 2              # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 3      # cave warriors go home to eat at this hunger
    CAVE_MIN_HP = 2         # warriors at or below this HP go home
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

        # 3) Spawning: prefer warriors while the Dragon is alive.
        free_farmers = [c for c in free if c.role == "Farmer"]
        if len(free_farmers) >= 2:
            if dragon_alive and spare >= self.WARRIOR_COST:
                for c in free_farmers[:2]:
                    groups[id(c)] = (c, "spawn warrior")
            elif n_farmers < self.FEW_FARMERS and spare >= self.FARMER_COST:
                for c in free_farmers[:2]:
                    groups[id(c)] = (c, "spawn farmer")

        # 4) Remaining free villagers: healthy, fed warriors attack; others farm.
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