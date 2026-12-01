## Analysis of the remaining failures

- **Win rate (33%, average 26 steps):** The Dragon regenerates 5 HP per step whenever nobody attacks it, so the main goal is to get as many warriors attacking as early as possible. The current code spawns at most one warrior per step and gates spawning on `steps_since_meal <= 1`, which slows the army down.
- **No-warrior case:** When no warriors exist, the code sends farmers to the Cave with 3-damage-less attacks instead of using them to spawn. The hint says farmers should stay in the Village and spawn a warrior, so the fix is to stop that rule and let farmers accumulate wheat and spawn.
- **Spawn hint at 12–34 wheat:** The code was not spawning even with enough wheat, because the spawn pool was too strict and the reserve was too large. The reserve is now small (2 wheat), and spawning loops over every available pair.

## Revised strategy

**Village**
1. **Feed the hungry:** Villagers with `steps_since_meal >= 3` eat first, most hungry first, while wheat lasts.
2. **Spawn warriors as early as possible:** Pair up idle farmers (`steps_since_meal <= 2`, `hp >= 2`) and assign each pair to "spawn warrior" while wheat covers 12 plus a 2-wheat reserve. Warriors are preferred over farmers because they deal 3 damage per step, compared with 1 for a farmer.
3. **Warriors attack:** Every warrior not eating goes to "cave".
4. **Farmers farm:** Remaining farmers stay in the Village and produce wheat. This also covers the no-warrior case, where farmers build wheat until they can spawn.

**Cave**
- Villagers with `steps_since_meal >= 3` return to the Village to eat.
- Farmers at 1 HP retreat. Everyone else attacks.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes early damage: spawn warriors from idle farmer pairs as soon as
    wheat allows, send every non-hungry warrior to attack, and keep villagers
    fed before they reach the 6-step starvation limit.
    """

    EAT_THRESHOLD = 3          # village: eat once this many steps have passed without food
    RETURN_THRESHOLD = 3       # cave: go back to eat at this hunger level
    SPAWN_IDLE_STEPS = 2       # farmers this recently fed may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_WHEAT = 2          # small wheat reserve kept for meals
    MAX_POPULATION = 15

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_total = len(environment.warriors) + len(environment.farmers)
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

        # 1) Feed the hungry, most hungry first.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if wheat >= 1:
                assign(c, "eat")
                wheat -= 1
            else:
                assign(c, "farm")

        free = [c for c in components if id(c) not in assigned]

        # 2) Spawn warriors from pairs of idle farmers, as many as wheat allows.
        spawn_pool = [c for c in free
                      if c.role == "Farmer" and c.hp >= 2
                      and c.steps_since_meal <= self.SPAWN_IDLE_STEPS]
        while (len(spawn_pool) >= 2
               and wheat >= self.WARRIOR_SPAWN_WHEAT + self.RESERVE_WHEAT
               and n_total < self.MAX_POPULATION):
            pair = spawn_pool[:2]
            spawn_pool = spawn_pool[2:]
            for c in pair:
                assign(c, "spawn warrior")
            wheat -= self.WARRIOR_SPAWN_WHEAT
            n_total += 1

        # 3) Every remaining warrior goes to the Cave to attack.
        # 4) Every remaining farmer farms to produce wheat.
        for c in free:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                assign(c, "cave")
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD:
                environment.assign_group(c, "village")
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```