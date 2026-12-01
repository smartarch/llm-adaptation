## Analysis of the remaining failures

- **Win rate 33%, average 26 steps:** The Dragon has 100 HP, so it needs about 100 damage. Warriors do 3 per step, so the army has to be large and attacking nearly every step. The Dragon also regenerates 5 HP per step on any step in which nobody attacks.
- **Return threshold too late:** The previous return rule sent warriors home only at `steps_since_meal >= 3`, and the village cycle then pulled them back out late. Attackers therefore spent many steps idle, and when several warriors left together, the Cave went empty for a step and the Dragon regenerated.
- **Staggering attacks:** Each warrior can attack for about 4 steps before it must eat, so the warriors should be staggered. Some are always in the Cave while others travel and eat, so the Dragon never gets a full step of regeneration.
- **Wasted wheat and spawns:** Spawning was gated by a tight reserve and by the Dragon HP check, so warriors appeared late.

## Revised strategy

**Cave**
- A villager with `steps_since_meal >= 4` returns to the Village. This leaves a 2-step margin before the 6-step starvation limit, which covers the travel step.
- Farmers at 1 HP retreat. Everyone else attacks.

**Village**
1. **Feed:** Any villager with `steps_since_meal >= 3` eats first, most hungry first, while wheat lasts.
2. **Spawn warriors:** Pairs of idle farmers (`steps_since_meal <= 2`, `hp >= 2`) are assigned to "spawn warrior" as often as wheat allows, keeping a 2-wheat reserve. This happens while the population is under the cap.
3. **Attack:** Every remaining warrior goes to the Cave. Warriors that just ate (`steps_since_meal` 0 to 2) leave immediately, which keeps the Cave staffed.
4. **Endgame farmers:** From step 10 onward, farmers that are not spawning and have at least 2 HP join the attack while wheat stays above 4, because every point of damage counts once the Dragon is low.
5. **Everyone else farms.**

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Maximizes damage early: spawn warriors from idle farmer pairs as soon as
    wheat allows, keep warriors attacking every step, and rotate them back to
    the Village to eat before they can starve. Farmers join the attack in the
    endgame when wheat is plentiful.
    """

    CAVE_RETURN_STEPS = 4      # leave the Cave to eat once this hungry (limit is 6)
    VILLAGE_EAT_STEPS = 3      # eat in the Village once this hungry
    SPAWN_IDLE_STEPS = 2       # farmers this recently fed may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_WHEAT = 2
    MAX_POPULATION = 15
    ENDGAME_STEP = 10
    ENDGAME_MIN_WHEAT = 4

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_total = len(environment.warriors) + len(environment.farmers)
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

        # 1) Feed the hungry, most hungry first.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.VILLAGE_EAT_STEPS],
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

        # 3) Every remaining warrior attacks from the Cave.
        for c in free:
            if id(c) not in assigned and c.role == "Warrior":
                assign(c, "cave")

        # 4) Remaining farmers: join the attack in the endgame, otherwise farm.
        endgame = step >= self.ENDGAME_STEP and wheat >= self.ENDGAME_MIN_WHEAT
        for c in free:
            if id(c) in assigned:
                continue
            if endgame and c.hp >= 2:
                assign(c, "cave")
                wheat -= 0  # attacking farmers still need meals, handled by the cave return rule
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN_STEPS:
                environment.assign_group(c, "village")
            elif c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```