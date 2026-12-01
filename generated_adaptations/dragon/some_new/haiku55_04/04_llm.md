## Revised strategy: Aggressive Warrior Rotation with Earlier Spawning

The previous version won 0% of games. Its spawn gate required three free farmers, so the warrior count stayed too low, and the attack window was too short. This revision changes three things:

1. **Spawn earlier and more often.** A Warrior is spawned whenever wheat covers the 12-wheat cost plus a small reserve, and the reserve is smaller when no Warriors exist. Two farmers form the spawn group. The rule that at least one farmer stays on the farm is kept, so wheat income continues.
2. **Longer attack windows with a safe starvation margin.** Warriors attack while `steps_since_meal <= 3` and leave the Cave at 4. In the Village, they eat once `steps_since_meal >= 3`. Each villager therefore eats at least every 6 steps, and the rotation keeps attackers and eaters cycling.
3. **Feeding stays first.** The most starved villagers eat first, limited by available wheat. Farmers stay on the farm unless they are in the Cave, where they attack only while fed.

Every component is assigned in each step, and only the specified group IDs are used.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this value (starvation at 6)
    EAT_THRESHOLD = 3
    # Village: a warrior with steps_since_meal at or below this may go to the Cave
    CAVE_ENTRY_MAX = 2
    # Cave: attack while steps_since_meal is at or below this value
    CAVE_ATTACK_MAX = 3
    # Cave: leave for the Village at or above this value
    CAVE_LEAVE_AT = 4
    # Upper bound on the number of Warriors
    MAX_WARRIORS = 20
    WARRIOR_COST = 12
    FARMER_COST = 10

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        eater_ids = {id(c) for c in eaters}
        for c in eaters:
            environment.assign_group(c, "eat")
        wheat_left = wheat - len(eaters)

        remaining = [c for c in components if id(c) not in eater_ids]

        # 2. Spawning: a new Warrior whenever affordable (keeping a small reserve)
        spawn_ids = set()
        reserve = 1 if num_warriors == 0 else total_villagers // 2
        if (num_warriors < self.MAX_WARRIORS
                and wheat_left - self.WARRIOR_COST >= reserve):
            farmers_rem = [c for c in remaining if c.role == "Farmer"]
            warriors_rem = [c for c in remaining if c.role == "Warrior"]
            spawners = None
            # Prefer two farmers, but keep at least one farmer on the farm
            if len(farmers_rem) >= 2 and (len(farmers_rem) - 2 >= 1 or num_warriors == 0):
                spawners = farmers_rem[:2]
            elif num_warriors == 0 and len(remaining) >= 2:
                spawners = remaining[:2]
            if spawners:
                for c in spawners:
                    environment.assign_group(c, "spawn warrior")
                    spawn_ids.add(id(c))
                wheat_left -= self.WARRIOR_COST

        # 3. Everyone else: fed warriors go hunting, the rest farm
        for c in remaining:
            if id(c) in spawn_ids:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= self.CAVE_ENTRY_MAX:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_LEAVE_AT:
                # Too hungry: return to the Village to eat
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                # Fed and within the starvation margin: attack
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```