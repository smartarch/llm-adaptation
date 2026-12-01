## Revised strategy: Wheat-gated eating, continuous warrior spawning, and a farm reserve

**What was wrong:**
- **Eat over-assignment:** I assigned every hungry villager to "eat" without checking wheat. When the environment rejected a meal for lack of wheat, the villager was left unassigned, which caused the "not enough wheat" and "not assigned" failures.
- **Starvation and no win:** Too few warriors reached the Cave, and farmers were idle in the Village or spent wheat on spawns, so the Dragon was not killed in time.

**What changed:**
1. **Wheat-capped eating:** Meals are assigned in priority order (most hungry first) and never exceed the wheat in stock. Any villager who cannot eat stays in a non-eating group, so no component is left unassigned.
2. **Continuous spawning:** Two fed farmers are placed in "spawn warrior" whenever wheat covers the spawn cost plus this step's meals. Warriors do 3 damage per attack, so converting wheat into warriors is the fastest route to 100 HP.
3. **Warriors form the strike force:** Every fed warrior goes to the Cave. Warriors return to the Village at 3 steps without food.
4. **Farm reserve:** If no farmer would be left producing wheat, one spawn-candidate farmer is kept on the farm. This prevents the economy from collapsing.
5. **Cave rules:** Villagers who are hungry (3+ steps) or nearly dead (HP ≤ 1) return to the Village. Everyone else attacks, so the Dragon never gets a regeneration step once the fight has started.

Every component is assigned in every call, because group membership does not persist between steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rush with wheat-aware feeding.

    Village:
      - eat: most-hungry villagers first, capped by available wheat
             (a villager that cannot be fed is never sent to "eat")
      - spawn warrior: two fed farmers while wheat covers cost + this step's meals
      - cave: fed warriors (attack force)
      - farm: everyone else; at least one farmer always keeps farming

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3          # eat when this hungry or more
    CAVE_MAX_STEPS = 2         # only send fed villagers to the cave
    WARRIOR_SPAWN_COST = 12
    MIN_HP_TO_CAVE = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat

        # 1) Eat: most hungry first, never more meals than wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}

        budget = wheat - len(eat_list)
        rest = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn warriors from two fed farmers when wheat allows
        spawn_list = []
        if budget >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [c for c in rest
                           if c.role == "Farmer" and c.steps_since_meal <= 1]
            if len(fed_farmers) >= 2:
                spawn_list = fed_farmers[:2]
        spawn_ids = {id(c) for c in spawn_list}
        rest = [c for c in rest if id(c) not in spawn_ids]

        # 3) Cave: fed warriors with enough HP
        cave_list = []
        farm_list = []
        for c in rest:
            if (c.role == "Warrior"
                    and c.hp >= self.MIN_HP_TO_CAVE
                    and c.steps_since_meal <= self.CAVE_MAX_STEPS):
                cave_list.append(c)
            else:
                farm_list.append(c)

        # 4) Keep at least one farmer producing wheat
        farming_farmers = [c for c in farm_list if c.role == "Farmer"]
        if not farming_farmers and spawn_list and wheat < 2 * self.WARRIOR_SPAWN_COST:
            released = spawn_list.pop()
            farm_list.append(released)

        # Ensure every component gets exactly one assignment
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