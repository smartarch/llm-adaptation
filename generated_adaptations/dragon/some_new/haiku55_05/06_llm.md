## Revised strategy: Spawn-first economy, then a continuous warrior strike

**What was wrong:**
- **Spawning almost never fired.** The previous code only used farmers with `steps_since_meal <= 1` as spawn candidates. Farmers eat only at 3 steps hungry, so most of them were at 2 or more steps and never qualified. The optional-test failures at steps 2, 3, 6 and so on come from this.
- **The Dragon was never killed.** Too few warriors reached the Cave, and the farmers were kept on the farm even though their 1-damage attacks are wasted in the Cave. With spawning stalled, the army never got large enough to deal 100 damage plus regeneration within 30 steps.

**What changed:**
1. **Eat with a wheat cap.** Villagers with `steps_since_meal >= 3` eat first, most hungry first, and never more meals than wheat in stock. This keeps the starvation limit intact and avoids the "not enough wheat" rejection.
2. **Keep a minimal farm.** One farmer always stays on the farm to keep wheat flowing. Everyone else is free to be used.
3. **Spawn warriors aggressively.** Whenever wheat left after meals covers 12, two free villagers are placed in "spawn warrior". Farmers are used first, so warriors stay available to fight. The filter is `steps_since_meal <= 2`, not `<= 1`, so more villagers qualify.
4. **Attack with every fed warrior.** Fed warriors with HP ≥ 2 go to the Cave. Early in the fight, every warrior attacks, so the Dragon never gets a regeneration step.
5. **Rotate out at hunger 3.** In the Cave, villagers at `steps_since_meal >= 3` or HP ≤ 1 return to the Village. Everyone else attacks.

Every component is assigned exactly once in every call, because group membership does not persist between steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Spawn-first economy, then a continuous warrior strike.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - farm: keep one farmer working for wheat income
      - spawn warrior: two free villagers (farmers first) per 12 spare wheat
      - cave: fed warriors (steps <= 2, hp >= 2) attack the dragon
      - farm: everyone else

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3          # eat (village) / return (cave) when this hungry
    CAVE_MAX_STEPS = 2         # only fed villagers are sent to the cave
    WARRIOR_SPAWN_COST = 12
    MIN_HP_TO_CAVE = 2
    MIN_FARMERS_FARMING = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Keep a minimal farm so wheat income never collapses
        farmers = [c for c in pool if c.role == "Farmer"]
        farmers.sort(key=lambda c: c.steps_since_meal)
        farm_must = farmers[:self.MIN_FARMERS_FARMING]
        farm_must_ids = {id(c) for c in farm_must}

        # 3) Spawn warriors from free villagers, farmers first
        spawnable = [c for c in pool
                     if id(c) not in farm_must_ids and c.steps_since_meal <= 2]
        spawnable.sort(key=lambda c: (c.role != "Farmer", c.steps_since_meal))

        spawn_list = []
        while wheat_left >= self.WARRIOR_SPAWN_COST and len(spawnable) >= 2:
            pair = spawnable[:2]
            spawnable = spawnable[2:]
            spawn_list.extend(pair)
            wheat_left -= self.WARRIOR_SPAWN_COST
        spawn_ids = {id(c) for c in spawn_list}

        # 4) Remaining villagers: fed warriors attack, the rest farm
        rest = [c for c in pool
                if id(c) not in farm_must_ids and id(c) not in spawn_ids]
        cave_list = []
        farm_list = list(farm_must)
        for c in rest:
            if (c.role == "Warrior"
                    and c.hp >= self.MIN_HP_TO_CAVE
                    and c.steps_since_meal <= self.CAVE_MAX_STEPS):
                cave_list.append(c)
            else:
                farm_list.append(c)

        # Every component gets exactly one assignment
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_list:
            environment.assign_group(c, "spawn warrior")
        for c in cave_list:
            environment.assign_group(c, "cave")
        for c in farm_list:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```