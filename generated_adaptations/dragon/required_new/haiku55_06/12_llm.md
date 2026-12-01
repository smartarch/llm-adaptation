## Diagnosis

Four things limit the win rate:

- **Wasted wheat from over-feeding.** Villagers in the Village eat when `steps_since_meal >= 2`, so each one eats about every 3 steps. Eating every 4 to 5 steps is still safe, and the saved wheat funds warriors sooner.
- **Too many villagers idle on the farm.** Farmers beyond the economy target go to the Cave, but the spawn pairs and the farm split leave the Cave with fewer attackers than the economy could support.
- **Spawning stops too early.** The step-22 cutoff stops warrior production while wheat is still available.
- **Starvation edge case.** Recalling at 4 steps and feeding in the Village at 2 gave a poor margin for the trip. Recalling at 3 and feeding at 3 keeps every villager within the 6-step limit, with a one-step margin for the trip back.

## Revised strategy

1. **Feed on a fixed schedule.** A Village villager eats when `steps_since_meal >= 3`. Anyone at 5 eats regardless of wheat, so starvation is impossible.
2. **Reserve wheat for next step.** Wheat for villagers who will be due next step is protected before any spawn.
3. **Spawn warriors as long as the Dragon lives.** Each affordable spawn takes two idle villagers, with farmers used as spawn material. The cutoff moves to step 26, because a warrior still adds damage in the last few steps.
4. **Economy with a small farm.** Up to two farmers stay on the farm only while wheat is below the cost of a warrior plus the reserve. Otherwise all idle villagers attack.
5. **Attack every step.** Cave villagers attack while `steps_since_meal <= 2`. At 3, they return to the Village to eat, which keeps every villager well within the starvation limit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Lean-feeding, continuous-attack strategy.
    - Village: feed on a 3-step schedule (forced at 5), reserve wheat for the
      next step's meals, spawn warriors while affordable (farmers used as spawn
      material), keep up to two farmers farming only while wheat is short, and
      send everyone else to the Cave.
    - Cave: attack while steps_since_meal <= 2; return to the village at 3.
    """

    EAT_THRESHOLD_VILLAGE = 3   # eat in the village at this many steps without food
    MUST_EAT_STEPS = 5          # must eat now at this point (starvation at 6)
    RECALL_THRESHOLD_CAVE = 3   # return to village at this many steps without food
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 26
    MAX_FARMERS_ON_FARM = 2
    WHEAT_TARGET = 13           # keep farming only while wheat is below this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _population(self, environment):
        return list(environment.warriors) + list(environment.farmers)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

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

        # 3. Spawn warriors while the Dragon is alive and wheat allows.
        #    Farmers are used as spawn material so warriors keep attacking.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and step < self.SPAWN_CUTOFF_STEP:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 4. Economy: a couple of farmers farm only while wheat is short.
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