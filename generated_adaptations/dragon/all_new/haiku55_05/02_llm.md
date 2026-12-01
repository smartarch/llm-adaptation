## Strategy: Warrior Rotation with Fed-Cycle Spawning

**Core idea:** Warriors do most of the damage (3 vs. 1), so the strategy sends warriors to the Cave to attack, and rotates them back to the Village before they can starve. Farmers stay on the farm to keep wheat flowing, which pays for meals and new warriors.

**Village logic (`assign_in_village`):**
1. **Eat first:** Any villager with `steps_since_meal >= 3` goes to "eat". The threshold of 3 leaves a safety margin below the 6-step starvation limit.
2. **Spawn warriors:** If enough wheat remains after reserving meals (12 for the spawn plus 1 per meal), and the Dragon is still alive, two fed farmers are placed in "spawn warrior". Only one spawn per step, so wheat is not overcommitted. Farmers are used as the spawn pair because they are the less useful attackers.
3. **Attack rotation:** Fed warriors (`steps_since_meal < 3`) go to "cave".
4. **Everyone else farms:** Remaining farmers go to "farm" to keep wheat income.

**Cave logic (`assign_in_cave`):**
1. Any villager with `steps_since_meal >= 3` returns to the Village ("village") to eat. The travel and eating steps keep them under the starvation limit.
2. Fed warriors "attack". Starving villagers cannot deal damage, so they are never left to attack.
3. Any fed non-warrior in the Cave also attacks, so no villager idles.

Every component is assigned exactly once per call. Attributes are read via `getattr` with defaults so the code tolerates missing fields.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rotation strategy:
      - Warriors do the damage (3 per attack) and are cycled between Cave and Village.
      - Farmers stay on the farm to produce wheat for meals and new warriors.
      - Any villager at 3+ steps without a meal is sent to eat (starvation occurs at 6).
      - Spare wheat is used to spawn warriors from a pair of farmers.
    """

    EAT_THRESHOLD = 3          # eat before reaching the 6-step starvation limit
    WARRIOR_SPAWN_COST = 12
    MEAL_COST = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _steps(self, c):
        return getattr(c, "steps_since_meal", 0)

    def _role(self, c):
        return getattr(c, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        dragon_hp = getattr(environment.dragon, "hp", 100)

        # 1) Hungry villagers must eat this step.
        eat = [c for c in comps if self._steps(c) >= self.EAT_THRESHOLD]
        rest = [c for c in comps if self._steps(c) < self.EAT_THRESHOLD]

        # 2) Possibly spawn one warrior from a pair of fed farmers.
        spawn = []
        wheat_after_meals = wheat - len(eat) * self.MEAL_COST
        farmer_pool = [c for c in rest if self._role(c) == "Farmer"]
        if (dragon_hp > 0
                and wheat_after_meals >= self.WARRIOR_SPAWN_COST
                and len(farmer_pool) >= 2):
            spawn = farmer_pool[:2]
            rest = [c for c in rest if c not in spawn]

        # 3) Fed warriors go to the Cave to attack; farmers keep farming.
        cave = []
        farm = []
        for c in rest:
            if self._role(c) == "Warrior" and dragon_hp > 0:
                cave.append(c)
            else:
                farm.append(c)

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
            if self._steps(c) >= self.EAT_THRESHOLD:
                # Starving soon: return to the Village to eat.
                environment.assign_group(c, "village")
            else:
                # Fed: attack the Dragon (starving villagers would deal no damage).
                environment.assign_group(c, "attack")
```