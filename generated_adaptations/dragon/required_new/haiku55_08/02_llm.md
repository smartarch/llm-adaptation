## Strategy: Warrior Rotation with Forced Feeding

**Goal:** Kill the Dragon (100 HP) within 30 steps while keeping every villager fed.

**Key observations:**
- Warriors deal 3 damage per attack versus 1 for farmers. Sending warriors to the Cave is the main source of damage.
- The Dragon regenerates 5 HP per step once attacked, but only in steps where nobody attacks. Keeping attacks continuous prevents that regeneration.
- A villager starves after 6 steps without eating. Every cave trip therefore has to end with a meal in the Village.
- Farmers are fragile and deal little damage, so they stay in the Village to farm, eat, and fund spawns.

**Village rules (`assign_in_village`):**
1. Any villager with `steps_since_meal >= 2` goes to "eat". This leaves a safety margin before the 6-step starvation limit.
2. Warriors that are recently fed (`steps_since_meal <= 1`) and healthy (`hp >= 3`) go to "cave" to attack, but only while the Dragon is alive.
3. If wheat is at least 12 (plus a small reserve) and two or more farmers are idle and fed, two of them go to "spawn warrior". Warriors add more damage per step than farmers.
4. Everyone else goes to "farm".

**Cave rules (`assign_in_cave`):**
1. Villagers with `steps_since_meal <= 3` and `hp > 0` stay in "attack", so attacks continue every step and the Dragon never regenerates.
2. Villagers with `steps_since_meal >= 4` go to "village" to eat before they starve.

**Expected cycle for one warrior:** eat at step t, leave at t+1, attack at t+2 and t+3, return at t+4 to t+5, eat on arrival. Staggering several warriors keeps the attack rate high. The cycle stays inside the 6-step limit.

**Robustness:** The code uses `getattr` with defaults so missing attributes do not crash it. It never sends all villagers to the Cave, so the population is not wiped out in one step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rotation strategy:
      - Warriors that were fed recently attack the Dragon in the Cave.
      - Every villager eats before reaching the starvation limit (6 steps).
      - Farmers stay in the Village to produce wheat, eat and fund spawns.
      - Extra warriors are spawned when wheat allows.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat in village when steps_since_meal >= this
    CAVE_ENTRY_MAX_STEPS = 1    # only enter cave if fed within this many steps
    CAVE_STAY_MAX_STEPS = 3     # keep attacking while steps_since_meal <= this
    MIN_HP_FOR_CAVE = 3
    WHEAT_RESERVE = 2           # extra wheat kept beyond spawn cost

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _steps(c):
        return getattr(c, "steps_since_meal", 0) or 0

    @staticmethod
    def _hp(c):
        return getattr(c, "hp", 0) or 0

    @staticmethod
    def _role(c):
        return getattr(c, "role", "")

    def _dragon_alive(self, environment):
        dragon = getattr(environment, "dragon", None)
        if dragon is None:
            return True
        return (getattr(dragon, "hp", 1) or 0) > 0

    def _wheat(self, environment):
        farm = getattr(environment, "farm", None)
        if farm is None:
            return 0
        return getattr(farm, "wheat", 0) or 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = self._dragon_alive(environment)
        wheat = self._wheat(environment)

        must_eat = []
        ready = []      # fed recently, not needing a meal
        for c in components:
            if self._steps(c) >= self.EAT_THRESHOLD_VILLAGE:
                must_eat.append(c)
            else:
                ready.append(c)

        # Decide which ready villagers go to the cave (warriors only).
        cave_team = []
        if dragon_alive:
            for c in ready:
                if (self._role(c) == "Warrior"
                        and self._steps(c) <= self.CAVE_ENTRY_MAX_STEPS
                        and self._hp(c) >= self.MIN_HP_FOR_CAVE):
                    cave_team.append(c)

        remaining = [c for c in ready if c not in cave_team]

        # Spawn a warrior if affordable and two idle farmers are available.
        spawn_team = []
        if wheat >= 12 + self.WHEAT_RESERVE:
            idle_farmers = [c for c in remaining if self._role(c) == "Farmer"]
            if len(idle_farmers) >= 2:
                spawn_team = idle_farmers[:2]

        spawn_ids = {id(c) for c in spawn_team}
        farm_team = [c for c in remaining if id(c) not in spawn_ids]

        for c in must_eat:
            environment.assign_group(c, "eat")
        for c in cave_team:
            environment.assign_group(c, "cave")
        for c in spawn_team:
            environment.assign_group(c, "spawn warrior")
        for c in farm_team:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) <= self.CAVE_STAY_MAX_STEPS and self._hp(c) > 0:
                environment.assign_group(c, "attack")
            else:
                # Too hungry to fight safely: return to eat.
                environment.assign_group(c, "village")
```