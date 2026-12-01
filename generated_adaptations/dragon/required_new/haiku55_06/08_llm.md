## Diagnosis

The strategy now avoids starvation, so the remaining failures are all "dragon not killed within 30 steps." The 33% win rate shows that the wins come from lucky seeds, and the average win takes 25 steps. The problem is damage throughput and timing:

- **The economy is too slow.** Each warrior costs 12 wheat, and a farmer produces only 5 per step. The strategy kept too few farmers working, so warriors arrived late.
- **Attackers are idle too often.** Villagers in the spawn pair and extra farmers were kept out of the Cave for too long, even when the Dragon was already hurt.
- **The spawn cutoff is too early.** Warriors spawned after about step 24 barely contribute before the game ends.

## Revised strategy

1. **Feed by urgency.** Villagers with `steps_since_meal >= 2` in the Village eat, and anyone at 5 steps must eat regardless of wheat.
2. **Reserve wheat for the next step's meals.** Every villager who will be due for food next step is counted, and that wheat is protected from spawning.
3. **Spawn warriors early and often.** While wheat exceeds the reserve plus 12, idle villagers form spawn pairs, with farmers preferred as spawn material. The cutoff moves to step 27.
4. **Build the economy with the first farmers.** Up to three farmers stay on the farm while wheat is below 16. This is the fastest path to the next warrior.
5. **Attack with everyone else.** Remaining villagers go to the Cave, so damage starts as soon as the economy can support it.
6. **Rotate in the Cave.** Villagers attack while `steps_since_meal <= 3`. At 4, they return to the Village to eat, which keeps them safely below the 6-step starvation limit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Early-economy, then-mass-attack strategy.
    - Village: feed by urgency, reserve wheat for next step's meals, spawn
      warriors whenever affordable (preferring farmers as spawn pairs), keep
      up to three farmers farming while wheat is low, send the rest to the Cave.
    - Cave: attack while fed; return to the village at steps_since_meal >= 4.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat in the village at this many steps without food
    MUST_EAT_STEPS = 5          # must eat now at this point (starvation at 6)
    RECALL_THRESHOLD_CAVE = 4   # return to village at this many steps without food
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 27
    MAX_FARMERS_ON_FARM = 3
    WHEAT_TARGET = 16           # keep farming while wheat is below this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _population(self, environment):
        return list(environment.warriors) + list(environment.farmers)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, spawn, cave, farm = [], [], [], []
        budget = wheat

        # 1. Eat: most urgent first. Eating consumes 1 wheat each.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1 or c.steps_since_meal >= self.MUST_EAT_STEPS:
                eat.append(c)
                budget -= 1
        eat_ids = set(id(c) for c in eat)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2. Reserve wheat for villagers who will need a meal next step
        #    (everyone not eating now whose counter is already at least 1).
        reserve = 0
        for c in self._population(environment):
            if id(c) in eat_ids:
                continue
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE - 1:
                reserve += 1

        # 3. Spawn warriors whenever affordable while the Dragon is alive.
        #    Farmers are preferred as spawn material so warriors keep attacking.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and step < self.SPAWN_CUTOFF_STEP:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 4. Economy: up to three farmers keep farming while wheat is low.
        farmers_on_farm = 0
        for c in idle:
            if not dragon_alive:
                farm.append(c)
            elif (
                c.role == "Farmer"
                and budget < self.WHEAT_TARGET
                and farmers_on_farm < self.MAX_FARMERS_ON_FARM
            ):
                farm.append(c)
                farmers_on_farm += 1
            else:
                cave.append(c)

        for c in eat:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RECALL_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```