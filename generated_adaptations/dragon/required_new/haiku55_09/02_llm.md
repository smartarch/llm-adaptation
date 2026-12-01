## Strategy: Warrior-focused strike with a feeding and spawning loop

**Core idea:** Damage to the Dragon comes almost entirely from Warriors (3 damage per attack, versus 1 for Farmers). Farmers stay in the Village to produce wheat, which pays for meals and new Warriors. The Dragon regenerates 5 HP per step once attacked, so the strike should be sustained and continuous rather than intermittent.

**Village rules (`assign_in_village`):**
1. **Eat first.** Any villager with `steps_since_meal >= 3` goes to "eat". The threshold leaves margin under the 6-step starvation limit, including the one-step trip back from the Cave.
2. **Spawn Warriors.** If wheat covers the meals this step plus 12 for a Warrior, two fed Farmers are placed in "spawn warrior". Farmers are used as spawners because they are the less valuable attackers. Spawning stops after step 20, when there is too little time left for a new Warrior to matter.
3. **Strike.** Healthy, fed Warriors (`hp > 2`, `steps_since_meal < 3`) go to "cave".
4. **Farm.** Everyone else, mainly Farmers, goes to "farm".

**Cave rules (`assign_in_cave`):**
1. Villagers that are starving-prone (`steps_since_meal >= 3`) or fragile (`hp <= 2`) return to "village" to eat or recover. This prevents a Dragon counterattack from killing them and keeps them from starving while inside the Cave.
2. Other villagers in the Cave are assigned to "attack". Since the Dragon can hit everyone in the Cave for 1 damage, fragile units are kept out.
3. Anyone left over stays in "cave".

Every component is assigned in every step, so no villager keeps a stale group.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-focused strike with a feeding and spawning loop.
    - Farmers stay in the Village to produce wheat (food + new Warriors).
    - Warriors form the strike force in the Cave.
    - Villagers are fed before they reach the 6-step starvation limit.
    - Fragile or hungry villagers rotate back to the Village.
    """

    EAT_THRESHOLD = 3      # eat when this many steps have passed without a meal
    RETURN_THRESHOLD = 3   # leave the Cave when hungry at this level
    MIN_HP_TO_FIGHT = 3    # below this, a villager retreats (Dragon hits 1 dmg)
    WARRIOR_COST = 12
    FARMER_COST = 10
    SPAWN_CUTOFF_STEP = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = {}

        # 1) Feeding: anyone close to starving eats this step.
        eaters = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        for c in eaters:
            assigned[id(c)] = "eat"
        wheat_after_eating = wheat - len(eaters)

        # 2) Spawning: prefer new Warriors (best damage dealers), using fed Farmers as spawners.
        fed_free = [c for c in components
                    if id(c) not in assigned and c.steps_since_meal < self.EAT_THRESHOLD]
        spawners_pool = [c for c in fed_free if c.role == "Farmer"]
        if (step < self.SPAWN_CUTOFF_STEP
                and wheat_after_eating >= self.WARRIOR_COST
                and len(spawners_pool) >= 2):
            for c in spawners_pool[:2]:
                assigned[id(c)] = "spawn warrior"

        # 3) Everyone else: fed, healthy Warriors strike; the rest farm.
        for c in components:
            if id(c) in assigned:
                continue
            if (c.role == "Warrior"
                    and c.hp > self.MIN_HP_TO_FIGHT
                    and c.steps_since_meal < self.EAT_THRESHOLD):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp <= self.MIN_HP_TO_FIGHT:
                # Hungry or fragile: go home to eat / recover.
                environment.assign_group(c, "village")
            elif c.steps_since_meal < self.RETURN_THRESHOLD:
                # Fed and healthy: keep hitting the Dragon.
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```