## Diagnosis

The last several versions all tuned the same thresholds, and the win rate did not move past 33%. The problem is the overall timing plan, not the thresholds:

- **Attacking early wastes damage.** Attacks made while only a few warriors are available do little, and they start the Dragon's 5 HP per step regeneration. Attacks that stop and restart are also wasteful.
- **Spawns are too slow.** A warrior costs 12 wheat, and the spawn pair is idle for that step. Spawning only from leftover wheat gave too few warriors by the time the fight began.
- **Farmers are underused.** One farmer produces 5 wheat per step and eats only about 0.25 wheat per step, so one or two farmers can fund food and a steady stream of warriors. Keeping many farmers in the Cave for 1 damage each is the weakest use of them.

## Revised strategy: build, then strike

1. **Build phase (before the main attack).** Farmers farm to produce wheat. Warriors stay in the Village as spawn pairs while wheat is available, and each affordable warrior costs one pair. The Dragon is untouched during this phase, so there is no regeneration to fight.
2. **Strike phase.** Once enough warriors exist, or the build window closes, every warrior and most farmers go to the Cave and attack every step. Only one or two farmers stay on the farm to keep food and wheat flowing.
3. **Feeding.** Villagers in the Village eat when `steps_since_meal >= 3`, and anyone at 5 eats regardless of wheat. A reserve for next step's meals is protected before any spawn.
4. **Cave rotation.** Cave villagers attack while `steps_since_meal <= 2`, then return to eat at 3. This keeps every villager well inside the 6-step starvation limit.

I have not been able to run the test suite or the simulation against this version, so treat the thresholds as a starting point to verify.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Build-then-strike strategy.
    - Build phase: farmers farm for wheat; warriors are spawned from idle pairs
      whenever wheat exceeds the next-step food reserve plus a warrior's cost.
    - Strike phase: once enough warriors exist or the build window closes, all
      warriors and most farmers attack every step, with one or two farmers kept
      on the farm for food.
    - Feeding: eat at 3 steps without food (forced at 5); recall from the Cave
      at 3 steps so nobody starves.
    """

    EAT_THRESHOLD_VILLAGE = 3
    MUST_EAT_STEPS = 5
    RECALL_THRESHOLD_CAVE = 3
    WARRIOR_COST = 12
    BUILD_END_STEP = 10          # start striking at this step at the latest
    STRIKE_WARRIORS = 5          # or once this many warriors exist
    MIN_FARMERS_ON_FARM = 1
    LOW_WHEAT = 12               # keep a second farmer farming below this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _population(self, environment):
        return list(environment.warriors) + list(environment.farmers)

    def _strike_mode(self, environment, step):
        if environment.dragon.hp < 100:
            return True
        if step >= self.BUILD_END_STEP:
            return True
        return len(environment.warriors) >= self.STRIKE_WARRIORS

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat
        strike = self._strike_mode(environment, step)

        eat, spawn, cave, farm = [], [], [], []
        budget = wheat

        # 1. Eat: most urgent first. Forced once a villager reaches MUST_EAT_STEPS.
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

        # 2. Reserve wheat for villagers who will be due for a meal next step.
        reserve = 0
        for c in self._population(environment):
            if id(c) in eat_ids:
                continue
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE - 1:
                reserve += 1

        # 3. Build phase: spawn warriors from idle pairs while wheat allows.
        #    Farmers are used as spawn material so warriors remain available.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and not strike:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 4. Assign the rest: keep farmers on the farm for food and wheat,
        #    send everyone else to the Cave to attack.
        farmers_idle = [c for c in idle if c.role == "Farmer"]
        others = [c for c in idle if c.role != "Farmer"]

        if strike:
            keep = self.MIN_FARMERS_ON_FARM + (1 if budget < self.LOW_WHEAT else 0)
            farm_farmers = farmers_idle[:keep]
            cave_farmers = farmers_idle[keep:]
        else:
            # Build phase: all idle farmers farm to fund warriors.
            farm_farmers = farmers_idle
            cave_farmers = []

        farm.extend(farm_farmers)
        if strike:
            cave.extend(others)
            cave.extend(cave_farmers)
        else:
            # Non-farmers idle during the build phase wait on the farm.
            farm.extend(others)

        if not dragon_alive:
            cave = []
            farm.extend(c for c in cave_farmers)
            farm.extend(c for c in others)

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