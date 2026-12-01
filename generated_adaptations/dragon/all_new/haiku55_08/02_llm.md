## Strategy: Eat-on-schedule, warrior-heavy cave rotation with opportunistic spawning

**Core idea:** The Dragon regenerates 5 HP per step once attacked, so damage must be sustained almost every step. Warriors (3 damage) are the main damage source, so the strategy maximizes warrior attacks, keeps the cave group rotating so nobody starves, and spawns warriors when wheat allows.

**Village rules (`assign_in_village`):**
1. **Eat first:** Any villager with `steps_since_meal >= 2` goes to "eat" while wheat lasts. The threshold is set at 2 rather than 5 to leave a safety margin under the 6-step starvation limit.
2. **Spawn warriors:** If wheat is at least 12 and there are at least two non-eating warriors, two of them go to "spawn warrior" for a new Warrior. Spawning is prioritized because each new warrior adds 3 damage per step.
3. **Attackers:** The remaining warriors go to "cave".
4. **Farming:** Everyone else (remaining farmers) stays on "farm" to produce wheat.

**Cave rules (`assign_in_cave`):**
1. **Rotate out before starvation:** Any villager with `steps_since_meal >= 3` returns to "village" to eat. This keeps them well within the 6-step limit even with the one-step travel time.
2. **Attack:** Everyone else in the cave goes to "attack". Warriors deal 3 damage and farmers deal 1, and no villager is in the cave long enough to starve.

**Trade-offs:** The 3-step return threshold means each villager spends roughly 3 of every 5 steps attacking, which is a reasonable balance between damage output and food. Farmers are kept at home to protect wheat income, since they are fragile (4 HP) and their wheat output funds both meals and spawns.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Heuristic strategy:
    - Villagers in the village eat once they have gone 2 steps without a meal
      (safety margin below the 6-step starvation limit).
    - Warriors are spawned in pairs when wheat >= 12 (more warriors = more damage).
    - Remaining warriors go to the cave to attack; farmers keep farming.
    - Villagers in the cave return to the village after 3 steps without a meal,
      so they never reach the starvation threshold, and otherwise keep attacking.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    SPAWN_WHEAT_WARRIOR = 12
    EAT_COST = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = set()

        # 1) Feed villagers who are getting hungry (priority over everything else)
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE and wheat >= self.EAT_COST:
                environment.assign_group(c, "eat")
                wheat -= self.EAT_COST
                assigned.add(c)

        # Villagers who are hungry but could not eat (no wheat) go farm; they'll
        # still be the first to be fed when wheat appears.
        remaining = [c for c in components if c not in assigned]

        # 2) Spawn a warrior if we can afford it and have two villagers to spend
        warriors_free = [c for c in remaining if c.role == "Warrior"]
        if wheat >= self.SPAWN_WHEAT_WARRIOR and len(warriors_free) >= 2:
            for c in warriors_free[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(c)
            wheat -= self.SPAWN_WHEAT_WARRIOR
            remaining = [c for c in components if c not in assigned]

        # 3) Send remaining warriors to the cave to attack; farmers keep farming
        for c in remaining:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(c)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                # Must go eat before starving
                environment.assign_group(c, "village")
            else:
                # Keep the dragon under constant pressure (prevents regeneration)
                environment.assign_group(c, "attack")
```