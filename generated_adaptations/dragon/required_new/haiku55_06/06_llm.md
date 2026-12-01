## Diagnosis

The two failures have different causes.

- **Starvation (`test_no_required_constraints_violated`).** Spawning and eating used all the wheat in a step. Next step, a villager became due to eat and the Farm had nothing to give. The reserve has to cover every villager who will need a meal on the following step, not just the wheat for this step's meals.
- **Not winning (`..._at_the_end`).** The economy never grew enough to field a large attacking force. I was also spawning too little and farming too little, so the Dragon regenerated faster than it was damaged.

## Revised strategy

1. **Reserve wheat for the next step.** Before spawning, I count every villager who will be due for a meal next step and keep that much wheat aside. Spawns are only allowed from the wheat left after that reserve.
2. **Eat in order of urgency.** Villagers with `steps_since_meal >= 2` in the Village eat. The most urgent go first, and anyone at 5 steps is guaranteed a meal, so no one reaches the 6-step limit.
3. **Build the economy first.** While wheat is below the cost of a warrior plus the reserve, farmers stay on the farm. Farmers produce 5 wheat per step, so they are the fastest way to fund spawns.
4. **Spawn warriors early.** Each affordable warrior spawn uses two idle villagers, preferring farmers so the warriors keep attacking.
5. **Attack in the middle game.** Once the Dragon has been hit, every step counts. Idle warriors and farmers go to the Cave to attack.
6. **Cave rotation.** Villagers attack while `steps_since_meal <= 3`. At 4, they return to the Village to eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-damage strategy with a wheat reserve for upcoming meals.
    - Village: feed the most urgent villagers first; reserve wheat for every
      villager who will need food next step; spawn warriors from idle villagers
      when wheat allows; keep farmers farming while wheat is scarce; send the
      rest to the Cave.
    - Cave: attack while fed; recall at steps_since_meal >= 4.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat in the village at this many steps without food
    MUST_EAT_STEPS = 5          # must eat now at this point (starvation at 6)
    RECALL_THRESHOLD_CAVE = 4   # return to village at this many steps without food
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 24
    MAX_FARMERS_ON_FARM = 3
    WHEAT_TARGET = 14           # keep farming while wheat is below this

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

        # Anyone who was due but could not eat is left on the farm (rare fallback).
        idle = [c for c in components if id(c) not in eat_ids]

        # 2. Reserve wheat for villagers who will need a meal next step.
        #    Count everybody in the population who has eaten at least once
        #    recently and is not already eating this step.
        upcoming = 0
        for c in self._population(environment):
            if c.location == "Village" and id(c) in eat_ids:
                continue
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE - 1:
                upcoming += 1
        reserve = upcoming

        # 3. Spawn warriors from idle villagers while the fight is on.
        #    Farmers are preferred as spawn material; warriors keep fighting.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        if dragon_alive and step < self.SPAWN_CUTOFF_STEP:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 4. Economy: farmers keep farming while wheat is below the target.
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