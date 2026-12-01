## Diagnosis

The constraint tests pass, but every simulated game is lost (0% win rate). The likely cause is the economy, not the damage rate. The last version spawned as many warriors as possible and sent healthy farmers to the Cave. That drained wheat and removed the farmers who produce it. Once wheat ran out, villagers starved or died before the Dragon fell.

## Changes

- **Farmers stay on the farm.** Only warriors attack. Farmers produce the wheat that every villager needs, and their 1 damage per step is small compared with the economic risk.
- **Conservative spawning.** A new warrior is spawned only if wheat still covers one meal for every living villager after the 12-wheat cost. This keeps the whole population fed through the next step, even if every villager needs food at once.
- **Warrior rotation unchanged.** Fed warriors (`steps_since_meal <= 1`) go to the Cave. In the Cave they retreat at 3 steps without food, and fragile farmers retreat at `hp <= 1`. These rules passed the constraint tests.
- **Feeding first.** Villagers at 2 steps without food eat before anything else, most urgent first, while wheat lasts.

I have not run the simulator on this version, so I can't confirm a win within 30 steps. The change targets the failure mode the last report suggests: running out of food and losing the economy. If the win rate stays at 0%, the next thing to check is whether the initial warriors reach the Cave early enough.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-only assault with a protected farm economy.

    Village: feed villagers at 2 steps without food (most urgent first, while
    wheat lasts). Spawn warriors only when wheat still covers one meal per
    living villager after the cost, so the economy never collapses. Fed
    warriors leave for the Cave; farmers keep farming to produce wheat.

    Cave: warriors attack until they have gone 3 steps without food, then
    return to the Village. Fragile warriors also return early.
    """

    EAT_THRESHOLD = 2           # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3      # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1     # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SPAWN_WHEAT = 10
    WARRIOR_MIN_HP_FOR_CAVE = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decision = [None] * n
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

        # 1) Feed the most urgent villagers first, only while wheat lasts.
        eat_candidates = [i for i in range(n)
                          if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        eat_candidates.sort(key=lambda i: components[i].steps_since_meal, reverse=True)
        for i in eat_candidates:
            if wheat >= 1:
                decision[i] = "eat"
                wheat -= 1

        # 2) Spawn warriors only if wheat still covers one meal per villager
        # after the cost, so the population can always be fed.
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        while (len(free_farmers) >= 2
               and wheat - self.WARRIOR_SPAWN_WHEAT >= population):
            a, b = free_farmers.pop(0), free_farmers.pop(0)
            decision[a] = "spawn warrior"
            decision[b] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT
            population += 1

        # 3) Fed warriors go to the Cave to attack.
        for i in range(n):
            c = components[i]
            if (decision[i] is None
                    and c.role == "Warrior"
                    and c.steps_since_meal <= self.WARRIOR_READY_STEPS
                    and c.hp >= self.WARRIOR_MIN_HP_FOR_CAVE):
                decision[i] = "cave"

        # 4) Everyone else works the farm (farmers keep producing wheat).
        for i in range(n):
            if decision[i] is None:
                decision[i] = "farm"

        for i in range(n):
            environment.assign_group(components[i], decision[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Retreat before the starvation window closes.
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                environment.assign_group(c, "village")
            # Fragile villagers retreat so the Dragon's area attack cannot kill them.
            elif c.role == "Warrior" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```