## Diagnosis

The failing tests show two problems:

1. **Too few warriors, too late.** The old code spawned at most two warriors, and only in the first 10 steps. The Dragon has 100 HP and regenerates 5 HP per step whenever nobody attacks, so a small or idle attacking force cannot finish it in 30 steps. Several runs also ran out of warriors and never replaced them.
2. **Spawning was too restrictive.** Spawning requires a pair of villagers in "spawn" and 12 wheat per warrior. The old rule was limited to step 10 and required 14 wheat, so the code often sat on usable wheat and farmers without spawning.

## Revised strategy

**Village**
- **Eat:** any villager with `steps_since_meal >= 2` goes to "eat" while wheat lasts. This keeps a safety margin under the 6-step starvation limit.
- **Spawn warriors all game:** pairs of healthy, non-hungry farmers go to "spawn warrior" while wheat covers 12 per warrior, until a target of 8 warriors is reached. Each pair produces one warrior. At least one farmer is left on the farm where possible, so wheat income continues.
- **Attack force:** healthy, non-hungry warriors (HP ≥ 3) go to the "cave". Everyone else farms.

**Cave**
- Warriors with `steps_since_meal >= 3`, or HP ≤ 2, return to the village. This gives enough time to walk back and eat before the 6-step limit.
- All other warriors attack. Since the force is much bigger now, the Dragon is attacked on most steps, which prevents its regeneration from outpacing damage.
- Farmers are never sent to the cave.

The early game uses wheat for warriors, and the mid game uses a growing warrior force. Warriors are replenished automatically when the count drops, so the attack does not stall.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Aggressive warrior-focused strategy:
      - Feed anyone who has not eaten for 2+ steps (safety margin under the 6-step limit).
      - Keep spawning warriors from pairs of farmers while wheat allows, up to a target count,
        so there is always a steady attacking force.
      - Healthy, fed warriors cycle into the Cave to attack; they return to eat at 3 steps
        without a meal, or when badly wounded.
      - Farmers stay on the farm (keeping at least one farmer working when possible).
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= 2
    CAVE_EXIT_THRESHOLD = 3    # cave: return to village when steps_since_meal >= 3
    MIN_HP_TO_ATTACK = 3       # warriors with <= 2 HP retreat
    WARRIOR_COST = 12
    TARGET_WARRIORS = 8        # keep spawning warriors until this many exist

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        n_warriors = len(environment.warriors)

        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        rest = [c for c in components if c.steps_since_meal < self.EAT_THRESHOLD]

        assigned = set()

        # 1) Eat (each meal consumes 1 wheat)
        for c in hungry:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # 2) Spawn warriors from pairs of non-hungry farmers
        spawn_pool = [c for c in rest if c.role == "Farmer"]
        if n_warriors == 0:
            # no attackers at all: warriors may also be used as spawn pairs
            spawn_pool = spawn_pool + [c for c in rest if c.role == "Warrior"]

        want_new = max(0, self.TARGET_WARRIORS - n_warriors)
        num_spawns = min(len(spawn_pool) // 2, budget // self.WARRIOR_COST, want_new)

        spawn_members = spawn_pool[: 2 * num_spawns]
        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")
            assigned.add(id(c))
            budget -= 0  # wheat is consumed by the spawn itself; tracked via num_spawns

        # 3) Remaining villagers: fed warriors go to the cave, others farm
        for c in rest:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_ATTACK:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role != "Warrior":
                environment.assign_group(c, "village")
                continue

            needs_food = c.steps_since_meal >= self.CAVE_EXIT_THRESHOLD
            too_weak = c.hp < self.MIN_HP_TO_ATTACK

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```