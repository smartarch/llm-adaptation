## Diagnosis of the 0% win rate

The last version failed for three reasons:

- **Farmers were sent to the Cave in the endgame.** Farmers have 4 HP and 1 damage, so they died to the Dragon's counterattacks. Each death also removed a spawn candidate.
- **Warriors were wiped out.** With no warriors left, the Dragon regenerated freely and the game was lost.
- **Too many rules interacted.** Thresholds for feeding, returning, spawning and the endgame all depended on each other, so the behavior was hard to predict.

## Revised strategy: warriors only, with a simple feeding cycle

The Dragon has 100 HP and regenerates 5 HP per step when nobody attacks, so the army has to attack almost every step. The Dragon's counterattack hits every villager in the Cave, so the strategy should also limit each warrior's time in the Cave.

**Village**
1. **Feed:** Any villager with `steps_since_meal >= 3` eats, most hungry first, while wheat lasts. Three steps leaves a margin before the 6-step limit.
2. **Spawn warriors:** Two idle farmers (`steps_since_meal <= 2`, `hp >= 2`) are put in "spawn warrior" whenever wheat covers 12 plus a reserve of 1 wheat per villager in the Cave that will need food. This repeats for as many pairs as wheat allows.
3. **Warriors attack:** Every remaining warrior goes to the Cave.
4. **Farmers farm:** All other farmers stay in the Village and produce wheat. Farmers never enter the Cave.

**Cave**
- Warriors with `steps_since_meal >= 4` return to the Village to eat. This is the point where the travel step plus the meal still stays under 6 steps of hunger.
- Warriors keep attacking otherwise. Farmers that somehow end up in the Cave return to the Village.

Every component is assigned to exactly one group in each call, and the group names match the list in the task.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors-only damage with a simple feeding cycle. Farmers stay in the
    Village, produce wheat, and spawn new warriors from idle pairs whenever
    wheat allows. Warriors attack in the Cave and return to eat after 4 steps
    of hunger, well before the 6-step starvation limit.
    """

    VILLAGE_EAT_STEPS = 3      # village: eat once this hungry
    CAVE_RETURN_STEPS = 4      # cave: go home to eat once this hungry
    SPAWN_MAX_STEPS = 2        # farmers fed this recently may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    RESERVE_PER_CAVE = 1       # wheat kept back for each warrior in the Cave

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        cave_count = sum(1 for w in environment.warriors if w.location == "Cave")
        reserve = cave_count + 1  # food for warriors in the cave plus one spare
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

        # 2) Spawn warriors from pairs of idle farmers while wheat allows.
        spawn_pool = [c for c in free
                      if c.role == "Farmer" and c.hp >= 2
                      and c.steps_since_meal <= self.SPAWN_MAX_STEPS]
        while len(spawn_pool) >= 2 and wheat >= self.WARRIOR_SPAWN_WHEAT + reserve:
            pair = spawn_pool[:2]
            spawn_pool = spawn_pool[2:]
            for c in pair:
                assign(c, "spawn warrior")
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Warriors go to the Cave to attack.
        # 4) Everyone else (farmers) farms.
        for c in free:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                assign(c, "cave")
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.CAVE_RETURN_STEPS:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```