## Strategy: Warrior-Focused Rush with Food Discipline

The strategy has three goals: kill the Dragon quickly, keep every villager fed within the 6-step starvation limit, and grow the attack force while wheat allows.

**Village (`assign_in_village`)**
1. **Eating first:** Any villager with `steps_since_meal >= 2` goes to "eat". The threshold is conservative, so no one reaches the 6-step starvation limit even with a round trip to the Cave. Eating is limited by available wheat.
2. **Spawning reinforcements:** If enough wheat remains after reserving food, two idle farmers are placed in "spawn warrior". Warriors deal 3 damage per attack versus 1 for farmers, so this increases damage output.
3. **Attack force:** Remaining warriors that are fed go to "cave".
4. **Economy:** Everyone else, including farmers, works the farm, which keeps wheat flowing for food and spawning.

**Cave (`assign_in_cave`)**
1. Villagers with `steps_since_meal >= 3` return to the "village" to eat, since they cannot eat in the Cave and starving villagers deal no damage.
2. All other villagers attack. Warriors contribute 3 damage per step, which outpaces the Dragon's 5 HP regeneration once several are attacking.

The thresholds (2 to eat in the Village, 3 to retreat from the Cave) keep each villager's meal gap under 6 steps. Any component not explicitly chosen falls back to a safe default group, so every component is always assigned.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-focused rush with food discipline.

    Village:
      - Hungry villagers (steps_since_meal >= 2) eat.
      - If wheat allows, two idle farmers are used to spawn a warrior.
      - Fed warriors go to the cave to attack.
      - Everyone else farms.

    Cave:
      - Villagers with steps_since_meal >= 3 return to the village to eat.
      - All other villagers attack the dragon.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = set()

        # 1. Feed hungry villagers first (food is reserved before anything else).
        eaters = [c for c in components
                  if getattr(c, "steps_since_meal", 0) >= self.EAT_THRESHOLD_VILLAGE]
        for c in eaters:
            environment.assign_group(c, "eat")
            assigned.add(id(c))
            wheat -= self.EAT_COST

        remaining = [c for c in components if id(c) not in assigned]

        # Only fed villagers are candidates for the attack or spawning.
        fed = [c for c in remaining if getattr(c, "steps_since_meal", 0) < 2]
        farmers_fed = [c for c in fed if c.role == "Farmer"]
        warriors_fed = [c for c in fed if c.role == "Warrior"]

        # 2. Spawn a warrior from two idle farmers if wheat is sufficient
        #    (after reserving food for this step's eaters).
        dragon_alive = environment.dragon.hp > 0
        if (dragon_alive and wheat >= self.WARRIOR_SPAWN_COST
                and len(farmers_fed) >= 2):
            spawn_pair = farmers_fed[:2]
            for c in spawn_pair:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))
            wheat -= self.WARRIOR_SPAWN_COST
            remaining = [c for c in remaining if id(c) not in assigned]

        # 3. Send fed warriors to the cave; everyone else farms.
        for c in remaining:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and dragon_alive and c in warriors_fed:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if getattr(c, "steps_since_meal", 0) >= self.RETURN_THRESHOLD_CAVE:
                # Starving soon: go eat, since starving villagers deal no damage.
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```