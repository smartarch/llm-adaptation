## Revised strategy: Batch Spawning and Full Warrior Pressure

The last version still failed to kill the Dragon within 30 steps. Its spawning was too slow, and it used only two farmers per step. The spec says that for every two villagers in the "spawn" group, one Warrior is spawned for each 12 wheat. The two farmers are not consumed, so batch spawning is possible. The changes are:

1. **Batch spawning.** Spawn as many Warriors per step as wheat allows. Each pair of fed farmers in "spawn warrior" yields one Warrior, limited by `wheat // 12`. Spawning is allowed through step 20, since later Warriors would not deal enough damage before step 30.
2. **Feed before spawning.** Villagers at `steps_since_meal >= 3` eat first, most starved first, limited by wheat. Spawning uses only the wheat that remains, so starvation is not caused by spawning.
3. **Full Warrior pressure.** Every fed Warrior goes to the Cave. Farmers not used for spawning stay on the farm for wheat income.
4. **Cave rotation.** Warriors attack while `steps_since_meal <= 2` and return to the Village at 3. They also withdraw at HP ≤ 2, so they are not lost to counterattacks. Each Warrior eats before the 6-step limit.
5. **One assignment per component.** A dictionary maps each component to one group, and `assign_group` is called once per component.

I could not run the simulator, so the thresholds are untested estimates.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this (starvation at 6)
    EAT_THRESHOLD = 3
    # Villagers with steps_since_meal at or below this count as fed
    FED_MAX = 1
    # Cave: attack while steps_since_meal is at or below this
    CAVE_ATTACK_MAX = 2
    # Cave: return to the Village at or above this
    CAVE_LEAVE_AT = 3
    # Warriors at or below this HP withdraw from the Cave
    WARRIOR_MIN_HP = 2
    # Farmers at or below this HP withdraw from the Cave
    FARMER_MIN_HP = 1
    # Warriors spawned later cannot deal enough damage before the deadline
    SPAWN_LAST_STEP = 20
    MAX_WARRIORS = 30
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        num_warriors = len(environment.warriors)
        groups = {}  # id(component) -> group name; each component gets exactly one

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        for c in eaters:
            groups[id(c)] = "eat"
        wheat_left = wheat - len(eaters)

        # 2. Spawning: pairs of fed farmers yield one Warrior per 12 wheat
        fed_farmers = [c for c in components
                       if id(c) not in groups
                       and c.role == "Farmer" and c.steps_since_meal <= self.FED_MAX]
        if step <= self.SPAWN_LAST_STEP and num_warriors < self.MAX_WARRIORS:
            affordable = wheat_left // self.WARRIOR_COST
            pairs = min(len(fed_farmers) // 2, affordable,
                        (self.MAX_WARRIORS - num_warriors))
            spawn_count = pairs * 2
            for c in fed_farmers[:spawn_count]:
                groups[id(c)] = "spawn warrior"
            wheat_left -= pairs * self.WARRIOR_COST

        # 3. Everyone else: fed warriors attack, all other villagers farm
        for c in components:
            if id(c) in groups:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= self.FED_MAX:
                groups[id(c)] = "cave"
            else:
                groups[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, groups[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            weak = (c.hp <= self.WARRIOR_MIN_HP if c.role == "Warrior"
                    else c.hp <= self.FARMER_MIN_HP)
            if c.steps_since_meal >= self.CAVE_LEAVE_AT or weak:
                # Too hungry or too weak: return to the Village
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```