## Diagnosis

The current code almost never attacks. A warrior is sent to the Cave when `steps_since_meal <= 1`. On its first Cave step its counter is about 2, and the retreat rule at `>= 2` sends it straight back. So the Dragon receives almost no damage, and the 0% win rate follows from that.

The earlier retreat threshold of 3 allowed attacks, but it failed the tests only because the "keep one attacker" override kept villagers in the Cave past their limit. Without that override, a retreat at 3 is the best balance: each warrior gets about two attack steps per trip and still reaches the Village in time to eat.

## Revised strategy

- **Cave:** retreat at `steps_since_meal >= 3`. Remove the "keep one attacker" override, since it caused the starvation violations. Fragile farmers (`hp <= 1`) still retreat.
- **Village:** unchanged. Villagers at 2 steps without food eat first, most urgent first, while wheat lasts. Warriors leave for the Cave right after eating (`steps_since_meal <= 1`). Spawning happens whenever wheat covers the cost plus meals due next step.
- **Timing:** a warrior that eats in the Village, leaves, and attacks for about two steps returns at about 4 steps without food, so it still eats before the 6-step limit.

I can't guarantee a win within 30 steps. The constraint timings in the tests are tight, and I haven't verified them against the simulator. This version should produce real damage and keep the starvation constraints.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rotation that actually deals damage while keeping villagers fed.

    Village: feed villagers at 2 steps without food (most urgent first, only
    while wheat lasts). Spawn warriors when wheat covers the cost plus the
    meals due next step. Send fed warriors to the Cave right after they eat,
    and fed farmers too when wheat is in surplus.

    Cave: attack until a villager has gone 3 steps without food, then return
    to the Village. Fragile farmers return early.
    """

    EAT_THRESHOLD = 2           # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3      # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1     # village: may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SURPLUS_WHEAT = 25   # farmers join the attack only with this much wheat
    FARMER_MIN_HP_FOR_CAVE = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decision = [None] * n
        wheat = environment.farm.wheat

        # 1) Feed the most urgent villagers first, only while wheat lasts.
        eat_candidates = [i for i in range(n)
                          if components[i].steps_since_meal >= self.EAT_THRESHOLD]
        eat_candidates.sort(key=lambda i: components[i].steps_since_meal, reverse=True)
        for i in eat_candidates:
            if wheat >= 1:
                decision[i] = "eat"
                wheat -= 1

        # 2) Spawn a warrior when wheat covers the cost plus meals due next step.
        soon_needing_food = sum(1 for i in range(n)
                                if components[i].steps_since_meal >= 1)
        free_farmers = [i for i in range(n)
                        if decision[i] is None and components[i].role == "Farmer"]
        if len(free_farmers) >= 2 and wheat - self.WARRIOR_SPAWN_WHEAT >= soon_needing_food:
            for i in free_farmers[:2]:
                decision[i] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Fed warriors go to the Cave.
        for i in range(n):
            if (decision[i] is None
                    and components[i].role == "Warrior"
                    and components[i].steps_since_meal <= self.WARRIOR_READY_STEPS):
                decision[i] = "cave"

        # 4) Fed farmers join the attack when wheat is in surplus.
        for i in range(n):
            c = components[i]
            if (decision[i] is None
                    and c.role == "Farmer"
                    and wheat >= self.FARMER_SURPLUS_WHEAT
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
        for c in components:
            # Retreat before the starvation window closes.
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                environment.assign_group(c, "village")
            # Fragile farmers retreat so the Dragon's area attack cannot kill them.
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```