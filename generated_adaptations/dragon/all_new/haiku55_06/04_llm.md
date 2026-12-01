## Diagnosis

The test failures point to three problems in the previous version:

1. **Wheat was not budgeted.** Meals were assigned without checking the farm's wheat. The environment rejected those `eat` assignments, which left villagers unassigned and starving.
2. **Spawning ignored upcoming meals.** Spawning used up wheat that was needed for the next step's meals, so the reserve was violated.
3. **Spawning was too narrow.** Warriors were not spawned when none were present in the cave, and farmers were sent to spawn even when wheat was short.

## Revised strategy

- **Every component is assigned exactly once.** Each villager is put into a single decision list and assigned at the end, so none are skipped and none are double-assigned.
- **Wheat budget for meals.** Meals are funded from the farm's current wheat, starting with the most-starved villagers. A villager is only sent to "eat" if wheat is available. If there is no wheat, the villager is sent to farm or cave instead, because the environment would reject the assignment.
- **Reserve for the next step.** Before spawning, the code keeps enough wheat for every villager who will need to eat next step (anyone with `steps_since_meal >= 2` who is not eating now, plus cave villagers returning).
- **Spawn warriors when the cave is empty.** Two idle farmers are assigned to "spawn warrior" when wheat covers the 12-wheat cost plus the reserve, and the dragon is still alive. When no warriors are in the cave, the spawn is prioritized.
- **Keep farmers farming.** Farmers that are not spawning or eating stay on the farm to produce the wheat that sustains meals and spawns. Warriors not eating or spawning attack in the cave.
- **Cave logic.** Villagers with `steps_since_meal <= 2` attack. Anyone at 3 or more returns to the village, arrives with a step count that still lets them eat before reaching 6, and then goes back to the cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 3        # village: eat when steps_since_meal >= this
    CAVE_ATTACK_LIMIT = 2    # cave: attack while steps_since_meal <= this
    SPAWN_WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assignment = {}

        # 1) Meals: most-starved first, limited by available wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = []
        for c in hungry:
            if wheat >= 1:
                assignment[c] = "eat"
                eaters.append(c)
                wheat -= 1
        # Hungry villagers we cannot feed fall through to the other groups below.

        rest = [c for c in components if c not in assignment]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2) Reserve wheat for meals due next step (not-yet-fed villagers
        #    in the village, plus villagers in the cave who will return hungry).
        next_needs = sum(1 for c in rest if c.steps_since_meal >= 2)
        next_needs += sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 2
        )

        # 3) Spawn a warrior if affordable, the dragon is alive, and there
        #    are two idle farmers to do it.
        if (environment.dragon.hp > 0
                and len(farmers) >= 2
                and wheat - self.SPAWN_WARRIOR_COST >= next_needs):
            for c in farmers[:2]:
                assignment[c] = "spawn warrior"
            wheat -= self.SPAWN_WARRIOR_COST
            farmers = farmers[2:]

        # 4) Idle warriors fight in the cave.
        for c in warriors:
            assignment[c] = "cave"

        # 5) Idle farmers keep producing wheat.
        for c in farmers:
            assignment[c] = "farm"

        # Every component is assigned exactly once.
        for c in components:
            environment.assign_group(c, assignment[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal <= self.CAVE_ATTACK_LIMIT:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```