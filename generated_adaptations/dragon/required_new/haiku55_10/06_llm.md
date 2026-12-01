## Diagnosis

The new failures come from four problems:

1. **Wheat accounting.** The eat group was assigned without checking whether enough wheat existed at that moment. Spawning also used up wheat that the next step's meals needed, so the wheat ran out.
2. **Unassigned villagers.** The code tracked assignments with `id(c)`. That approach is fragile, and some villagers were skipped. Tracking assignments by index into `components` is more reliable.
3. **Late cave retreat.** Villagers retreated at `steps_since_meal >= 4`. Walking home takes one step and eating happens the step after arrival, so that is too late. The threshold is now 3.
4. **Unsafe spawning.** Spawning was allowed whenever wheat covered 12, without reserving wheat for upcoming meals.

## Revised strategy

- **Index-based decisions.** Each villager gets exactly one decision, recorded by index. Every villager is then assigned exactly once.
- **Village, in order:**
  1. Eat for villagers with `steps_since_meal >= 2`, highest first, only while wheat remains. Each meal reduces the wheat budget.
  2. Spawn a warrior only if the wheat left after the cost still covers a reserve. The reserve is one wheat for every villager who will need a meal soon, plus a margin.
  3. Send fed warriors (`steps_since_meal <= 1`) to the Cave.
  4. Send healthy, fed farmers to the Cave only when the Dragon is at 15 HP or less.
  5. Everyone else farms.
- **Cave:**
  - Retreat at `steps_since_meal >= 3`, so the trip home and the meal happen before the 6-step limit.
  - Retreat farmers with `hp <= 1`.
  - Keep one attacker in the Cave when everyone would otherwise leave, so the Dragon never regenerates. That attacker is the one with the lowest `steps_since_meal`.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Staggered warrior rotation with wheat-safe feeding.

    Village: feed villagers at 2 steps without food (highest need first, only
    while wheat lasts), spawn warriors only when wheat covers the spawn cost
    plus the meals due soon, send fed warriors to the Cave, and farm otherwise.
    Cave: attack; retreat at 3 steps without food so the walk home and the
    meal finish before the 6-step starvation limit. One attacker always stays
    so the Dragon cannot regenerate.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3     # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1    # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FINISH_DRAGON_HP = 15      # farmers join the attack only when the Dragon is this low
    FARMER_MIN_HP_FOR_CAVE = 3
    SPAWN_MARGIN = 1           # extra wheat kept beyond the meals due soon

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decision = [None] * n
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # 1) Feed the most urgent villagers first, only while wheat lasts.
        eat_candidates = [i for i in range(n)
                          if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        eat_candidates.sort(key=lambda i: components[i].steps_since_meal, reverse=True)
        for i in eat_candidates:
            if wheat >= 1:
                decision[i] = "eat"
                wheat -= 1

        # 2) Spawn a warrior only if wheat covers the cost plus upcoming meals.
        # Upcoming meals: every villager who has eaten at least once recently
        # will need food again within about two steps.
        soon_needing_food = sum(1 for i in range(n)
                                if components[i].steps_since_meal >= 1)
        reserve = soon_needing_food + self.SPAWN_MARGIN
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        if len(free_farmers) >= 2 and wheat - self.WARRIOR_SPAWN_WHEAT >= reserve:
            for i in free_farmers[:2]:
                decision[i] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Fed warriors go to the Cave.
        for i in range(n):
            if (decision[i] is None
                    and components[i].role == "Warrior"
                    and components[i].steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 4) Healthy, fed farmers join the final attack.
        for i in range(n):
            c = components[i]
            if (decision[i] is None
                    and c.role == "Farmer"
                    and dragon_hp <= self.FINISH_DRAGON_HP
                    and c.hp >= self.FARMER_MIN_HP_FOR_CAVE
                    and c.steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 5) Everyone else works the farm.
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        n = len(components)
        retreat = [False] * n

        # Decide who must leave.
        for i in range(n):
            c = components[i]
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                retreat[i] = True
            elif c.role == "Farmer" and c.hp <= 1:
                retreat[i] = True

        # Keep the Cave occupied so the Dragon cannot regenerate.
        if n > 0 and all(retreat):
            keep = min(range(n), key=lambda i: components[i].steps_since_meal)
            retreat[keep] = False

        for i in range(n):
            environment.assign_group(components[i], "village" if retreat[i] else "attack")
```