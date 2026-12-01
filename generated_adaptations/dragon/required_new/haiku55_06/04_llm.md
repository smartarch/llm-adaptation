## Diagnosis

The previous version lost every game because it did too little damage in 30 steps:

- **Too little damage per step.** The Dragon regenerates 5 HP per step, so the net damage per step must be well above 5. A small group of attackers cannot outpace that.
- **Wheat was not invested in warriors.** The reserve rules blocked most spawns, and nearly all farmers went to the Cave for only 1 damage each, so wheat income collapsed.
- **Spawning stopped too early.** The cutoff at step 22 left too few steps to benefit from new warriors.
- **Failing end-state tests.** The Dragon was never killed, so the end-of-game checks failed.

## Revised strategy

1. **Feed first.** Any villager in the Village with `steps_since_meal >= 2` eats. Eating takes priority over everything else, so no one starves.
2. **Build the economy with farmers.** While wheat is below 12 (the warrior cost), up to two farmers stay on the farm. Farmers produce 5 wheat per step, which funds warriors quickly.
3. **Spawn warriors aggressively.** Whenever wheat is at least 12 plus a 1-wheat reserve and two idle villagers are available, they form a spawn pair. Farmers are preferred as the pair, since they are the weaker attackers and warriors are the ones who should fight. The spawn window now runs until step 24.
4. **Attack with everyone else.** Remaining villagers go to the Cave.
5. **Cave rotation.** A Cave villager attacks while `steps_since_meal <= 3`. At 4 or more, they return to the Village so they can eat before they reach the 6-step starvation limit.

This keeps damage flowing every step while the wheat economy stays funded. Warriors are added early, so the Dragon's regeneration is outpaced sooner.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-damage strategy.
    - Village: feed hungry villagers first, keep up to two farmers on the farm
      while wheat is scarce, spawn warriors from idle villagers whenever wheat
      allows, and send the rest to the Cave.
    - Cave: attack while the villager is safely fed; recall at steps_since_meal >= 4.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat when this many steps without food
    RECALL_THRESHOLD_CAVE = 4   # return to village at this many steps without food
    WARRIOR_COST = 12
    WHEAT_RESERVE = 1           # keep a little wheat for feeding
    SPAWN_CUTOFF_STEP = 24
    MAX_FARMERS_ON_FARM = 2
    FARM_WHEAT_TARGET = 12      # keep farming while wheat is below this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, spawn, cave, farm = [], [], [], []
        budget = wheat

        # 1. Feed the hungry first (most starved first). Eating consumes 1 wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1:
                eat.append(c)
                budget -= 1
            else:
                farm.append(c)  # cannot eat this step

        assigned = set(id(c) for c in eat + farm)
        idle = [c for c in components if id(c) not in assigned]

        # 2. Spawn warriors from idle villagers while the fight is on.
        #    Farmers are used as spawn material; warriors keep fighting.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and step < self.SPAWN_CUTOFF_STEP:
            while (
                len(idle) >= 2
                and budget - self.WARRIOR_COST >= self.WHEAT_RESERVE
            ):
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 3. Economy: keep up to two farmers farming while wheat is scarce.
        farmers_on_farm = 0
        for c in idle:
            if (
                dragon_alive
                and c.role == "Farmer"
                and budget < self.FARM_WHEAT_TARGET
                and farmers_on_farm < self.MAX_FARMERS_ON_FARM
            ):
                farm.append(c)
                farmers_on_farm += 1
            elif not dragon_alive:
                farm.append(c)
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