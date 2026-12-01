## Adaptation strategy

The strategy is a rotating, rule-based policy. It keeps warriors cycling between the Cave and the Village so that they attack the Dragon most steps and still eat in time, and it keeps farmers on the farm to produce wheat.

**Village (`assign_in_village`)**
1. **Eat:** any villager with `steps_since_meal >= 2` goes to "eat". This is a safety margin under the 6-step starvation limit. Eating is only possible if wheat is available, so the policy falls back to farming when the farm is empty.
2. **Spawn (early game only):** while `step <= 10` and wheat is at least 14, two non-hungry farmers are placed in "spawn warrior" to add an attacker. Farmers are used because they are poor attackers, so this costs little damage.
3. **Cave:** a warrior that is not hungry (`steps_since_meal < 2`) and has at least 3 HP goes to the Cave. Warriors are sent out in a staggered way, so the Dragon is rarely left unattacked, which avoids its 5 HP per step regeneration.
4. **Farm:** everyone else (all farmers, and warriors who are too weak) stays on the farm.

**Cave (`assign_in_cave`)**
1. **Return to eat:** any villager with `steps_since_meal >= 3`, or a warrior with 2 HP or less, goes to "village". This leaves a one-step margin before the 6-step starvation threshold, and it keeps weak warriors from dying to the Dragon's counterattacks.
2. **Attack:** every other warrior attacks.
3. **Stay:** any remaining villager stays in the Cave.

The code reads `environment.farm.wheat` and each component's `role`, `hp` and `steps_since_meal`, and it only uses `environment.assign_group` for assignments. Every component is assigned in every step, so no villager keeps a stale group.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Rotating strategy:
      - Warriors cycle between Cave (attack) and Village (eat), staggered so
        that the Dragon is attacked on most steps (avoids its regeneration).
      - Farmers stay on the farm to supply wheat for meals.
      - Early in the game, spare farmers spawn an extra warrior when wheat allows.
      - Villagers are sent to eat before they reach the 6-step starvation limit.
    """

    EAT_THRESHOLD = 2        # village: eat when steps_since_meal >= 2
    CAVE_EXIT_THRESHOLD = 3  # cave: return to village when steps_since_meal >= 3
    MIN_HP_TO_ATTACK = 3     # warriors with <= 2 HP retreat to the village
    SPAWN_STEP_LIMIT = 10
    SPAWN_WHEAT_MIN = 14     # 12 for a warrior plus a reserve for meals

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        remaining_wheat = wheat

        hungry = []
        healthy = []
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                hungry.append(c)
            else:
                healthy.append(c)

        # 1) Eat (each meal consumes 1 wheat)
        fed = []
        for c in hungry:
            if remaining_wheat >= 1:
                environment.assign_group(c, "eat")
                remaining_wheat -= 1
                fed.append(c)
            else:
                # no food available: keep farming to produce wheat
                environment.assign_group(c, "farm")

        assigned = set(id(c) for c in fed)
        assigned.update(id(c) for c in hungry if id(c) not in assigned)

        # 2) Early spawn of an extra warrior using two idle farmers
        spawn_done = False
        if step <= self.SPAWN_STEP_LIMIT and remaining_wheat >= self.SPAWN_WHEAT_MIN:
            spawn_candidates = [
                c for c in healthy
                if c.role == "Farmer" and c.steps_since_meal < self.EAT_THRESHOLD
            ]
            if len(spawn_candidates) >= 2:
                for c in spawn_candidates[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                spawn_done = True

        # 3) Warriors that are fed and healthy go to the cave; others farm
        for c in healthy:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_ATTACK:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            needs_food = c.steps_since_meal >= self.CAVE_EXIT_THRESHOLD
            too_weak = c.role == "Warrior" and c.hp < self.MIN_HP_TO_ATTACK

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                # farmers are poor attackers; keep them out of the fight
                environment.assign_group(c, "village")
```