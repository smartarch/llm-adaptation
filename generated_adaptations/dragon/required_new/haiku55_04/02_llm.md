## Strategy: Fed Warrior Strike with Farmer Economy

**Core idea:** Warriors do the fighting, since they deal 3 damage per attack versus 1 for farmers. Farmers stay in the Village to produce wheat, which pays for eating and for spawning new warriors.

**Starvation control:** The 6-step starvation limit is the main constraint on cave trips.
- In the Village, any villager with `steps_since_meal >= 2` goes to the "eat" group. This keeps everyone well inside the limit.
- In the Cave, a warrior that has reached `steps_since_meal >= 3` returns to the Village. Warriors only attack while they are still fed. The travel step and the eat step then fall within the 6-step window.
- Only warriors fight. Farmers never enter the Cave, because their 1 damage per attack is not worth the risk.

**Village assignments (each step):**
1. Hungry villagers (`steps_since_meal >= 2`) go to "eat". Each meal costs 1 wheat.
2. Fed warriors (`steps_since_meal <= 1`) go to "cave" while the Dragon is alive.
3. If wheat covers the spawn cost (12) plus the meals still needed, and the warrior count is below a cap, two fed farmers go to "spawn warrior" to create one new warrior per step.
4. All remaining villagers go to "farm".

**Cave assignments (each step):**
- Warriors with `steps_since_meal < 3` go to "attack", keeping the Dragon's regeneration off.
- Warriors at 3 or more steps since eating, and any farmers, go to "village".
- Cave villagers stay in the Cave only when no other option applies.

Keeping warriors attacking every step blocks the Dragon's 5 HP regeneration. The warrior count grows through spawning, which shortens the fight and keeps it within the 30-step limit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while they are fed; farmers stay in the Village
    producing wheat for meals and for spawning additional warriors.
    """

    EAT_THRESHOLD = 2       # village villagers eat when steps_since_meal >= this
    RETURN_THRESHOLD = 3    # cave villagers return when steps_since_meal >= this
    FED_FOR_CAVE = 1        # village warriors may leave for cave when steps_since_meal <= this
    MAX_WARRIORS = 10       # cap on total warriors we try to maintain
    WARRIOR_SPAWN_COST = 12

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, cave, spawn, farm = [], [], [], []
        hungry_ids = set()

        # 1. Hungry villagers eat first (prevents starvation).
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                eat.append(c)
                hungry_ids.add(id(c))

        # Each meal consumes 1 wheat.
        wheat_left = wheat - len(eat)

        fed = [c for c in components if id(c) not in hungry_ids]

        # 2. Decide whether to spawn a new warrior (needs 2 villagers + 12 wheat).
        total_warriors = len(environment.warriors)
        spawn_ids = set()
        if (dragon_alive and total_warriors < self.MAX_WARRIORS
                and wheat_left >= self.WARRIOR_SPAWN_COST):
            spawn_candidates = [c for c in fed
                                if c.role == "Farmer" and c.steps_since_meal <= self.FED_FOR_CAVE]
            if len(spawn_candidates) >= 2:
                for c in spawn_candidates[:2]:
                    spawn.append(c)
                    spawn_ids.add(id(c))

        # 3. Remaining fed villagers: fed warriors go fight, the rest farm.
        for c in fed:
            if id(c) in spawn_ids:
                continue
            if dragon_alive and c.role == "Warrior" and c.steps_since_meal <= self.FED_FOR_CAVE:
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
            if c.hp <= 0:
                continue
            if c.role == "Warrior" and c.steps_since_meal < self.RETURN_THRESHOLD:
                environment.assign_group(c, "attack")
            else:
                # Starving-risk or farmer: return to the Village to eat/farm.
                environment.assign_group(c, "village")
```