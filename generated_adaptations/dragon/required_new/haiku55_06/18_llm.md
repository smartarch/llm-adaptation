## Diagnosis

The new failures come from three bugs in my last version:

- **Meals exceeded the wheat supply.** The forced-meal rule (`or steps_since_meal >= MUST_EAT_STEPS`) sent villagers to "eat" with zero wheat. The environment rejects that, so those villagers were left unassigned, which caused the "not assigned" failures.
- **Assignments were not tracked in one place.** Villagers could be left out of every group list, so some never received an assignment.
- **The reserve was too small.** Spawning used wheat that villagers needed in the next few steps, so starvation followed.

## Revised strategy

1. **Meals are limited by wheat.** A villager eats only when a unit of wheat is available, and they are fed in order of urgency. Starvation is prevented by reserving wheat, not by forcing meals.
2. **Reserve before spawning.** Wheat is held back for every villager who will be due for a meal within the next step or two, so spawning never causes a shortage.
3. **Spawn warriors from idle pairs.** Spawns use farmers as the pair when possible, and only from wheat above the reserve.
4. **Keep the economy running.** When wheat is low, idle farmers stay on the farm, so wheat income continues.
5. **Strike when ready.** Once the Dragon is hit, or enough warriors exist, warriors and spare farmers attack every step.
6. **Single assignment map.** Every villager gets exactly one group, with "farm" as the default, so no one is left unassigned.
7. **Cave rotation.** A villager returns to the Village at 3 steps without food and eats on arrival.

I have not run the test suite on this version, so the thresholds may need adjusting.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Build-then-strike strategy with strict wheat accounting.
    - Meals are only assigned when wheat is actually available.
    - A reserve covers villagers who will be due for food soon, so spawning
      never causes starvation.
    - Every component is placed in exactly one group via a single map.
    """

    EAT_AT = 2                 # eat in the village at this many steps without food
    RESERVE_AT = 1             # villagers at this count will be due next step
    RECALL_AT = 3              # leave the cave at this many steps without food
    WARRIOR_COST = 12
    STRIKE_STEP = 12           # start the strike at this step at the latest
    STRIKE_WARRIORS = 6        # or once this many warriors exist
    SPAWN_CUTOFF_STEP = 22     # later warriors cannot pay back in time

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _strike_mode(self, environment, step):
        if environment.dragon.hp < 100:
            return True
        if step >= self.STRIKE_STEP:
            return True
        return len(environment.warriors) >= self.STRIKE_WARRIORS

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        budget = environment.farm.wheat
        strike = self._strike_mode(environment, step)

        group_of = {}

        # 1. Meals: most urgent first, limited by the wheat actually available.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1:
                group_of[id(c)] = "eat"
                budget -= 1

        idle = [c for c in components if id(c) not in group_of]

        # 2. Reserve wheat for villagers who will be due for a meal soon.
        reserve = 0
        for c in list(environment.warriors) + list(environment.farmers):
            if c.location == "Village" and id(c) in group_of:
                continue
            if c.steps_since_meal >= self.RESERVE_AT:
                reserve += 1

        # 3. Spawn warriors from idle pairs (farmers first) while wheat allows.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        can_spawn = dragon_alive and step < self.SPAWN_CUTOFF_STEP
        if can_spawn and not strike:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                group_of[id(idle[0])] = "spawn warrior"
                group_of[id(idle[1])] = "spawn warrior"
                idle = idle[2:]
                budget -= self.WARRIOR_COST
        elif can_spawn and strike:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                # Only farmers are used as spawn material in the strike phase.
                farmers_left = [c for c in idle if c.role == "Farmer"]
                if len(farmers_left) < 2:
                    break
                a, b = farmers_left[0], farmers_left[1]
                group_of[id(a)] = "spawn warrior"
                group_of[id(b)] = "spawn warrior"
                idle = [c for c in idle if c is not a and c is not b]
                budget -= self.WARRIOR_COST

        # 4. Everyone else: farm for wheat when it is short, otherwise attack.
        farmers = [c for c in idle if c.role == "Farmer"]
        warriors = [c for c in idle if c.role != "Farmer"]

        if not dragon_alive or not strike:
            for c in idle:
                group_of[id(c)] = "farm"
        else:
            # Keep farmers on the farm while wheat is short; the rest attack.
            keep = len(farmers) if budget < reserve + 2 else min(1, len(farmers))
            for c in farmers[:keep]:
                group_of[id(c)] = "farm"
            for c in farmers[keep:] + warriors:
                group_of[id(c)] = "cave"

        # 5. Assign every component exactly once; default to farming.
        for c in components:
            environment.assign_group(c, group_of.get(id(c), "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RECALL_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```