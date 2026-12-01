## Revised strategy: Warrior-first spawning with a no-warrior fallback

**What was wrong in the last version:**
- **Spawning was too conservative.** The spawn pool excluded any farmer who had already been spare for more than 2 steps, and it reserved a farmer every step. Spawns therefore fired late or not at all, even with 20 to 38 wheat in stock.
- **No fallback when the warrior count hit zero.** If every warrior was gone or starving, nothing forced a spawn, so the Dragon was left unattacked and the game was lost.

**What changed:**
1. **Eating stays wheat-capped.** Villagers with `steps_since_meal >= 3` eat first, most hungry first, and never more meals than wheat in stock. This keeps the 6-step starvation limit intact.
2. **Spawning gets priority over farming.** Pairs of spawn-eligible villagers (`steps_since_meal <= 2`, farmers first) go to "spawn warrior" for as long as spare wheat covers 12 per warrior. The filter is wider than before, so spawns fire as soon as wheat allows.
3. **Warrior fallback.** If there are no warriors anywhere, the reserved farmer is released and spawning ignores the farm reserve. This restores an attack force quickly.
4. **Minimal farm reserve.** Only one farmer is kept on the farm when some other farmer can be spawned. This keeps wheat income alive without blocking the army.
5. **Cave rules unchanged in spirit.** Fed warriors with HP ≥ 2 attack. Villagers who are hungry (≥ 3 steps) or nearly dead (HP ≤ 1) return to the Village.

Every component is assigned exactly once in every call, because group membership does not persist between steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-first economy with a no-warrior fallback.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - spawn warrior: pairs of spawn-eligible villagers (farmers first) while
        spare wheat covers the 12-wheat warrior cost
      - cave: fed warriors (steps <= 2, hp >= 2)
      - farm: everyone else, keeping one farmer on the farm when possible

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    CAVE_MAX_STEPS = 2
    WARRIOR_SPAWN_COST = 12
    MIN_HP_TO_CAVE = 2
    SPAWN_MAX_STEPS = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        no_warriors = (len(environment.warriors) == 0)

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn candidates: fed villagers, farmers first (warriors are the attackers)
        candidates = [c for c in pool if c.steps_since_meal <= self.SPAWN_MAX_STEPS]
        candidates.sort(key=lambda c: (c.role != "Farmer", c.steps_since_meal))

        # Keep one farmer on the farm unless there is no warrior at all
        farm_keep = []
        if not no_warriors:
            farmer_cands = [c for c in candidates if c.role == "Farmer"]
            all_farmers = [c for c in pool if c.role == "Farmer"]
            if len(all_farmers) <= 2 and farmer_cands:
                farm_keep = [farmer_cands[0]]
                candidates = [c for c in candidates if c is not farm_keep[0]]

        spawn_list = []
        while wheat_left >= self.WARRIOR_SPAWN_COST and len(candidates) >= 2:
            pair = candidates[:2]
            candidates = candidates[2:]
            spawn_list.extend(pair)
            wheat_left -= self.WARRIOR_SPAWN_COST
        spawn_ids = {id(c) for c in spawn_list}
        keep_ids = {id(c) for c in farm_keep}

        # 3) Remaining villagers: fed healthy warriors attack, the rest farm
        cave_list = []
        farm_list = list(farm_keep)
        for c in pool:
            if id(c) in spawn_ids or id(c) in keep_ids:
                continue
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