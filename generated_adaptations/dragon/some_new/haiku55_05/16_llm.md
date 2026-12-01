## Revised strategy: Guaranteed warrior recovery and farmer-first economy

**What was wrong in the last version:**
- **The farm-keep rule blocked the warrior fallback.** `farmer_pair_ok` required a surplus farmer. With two or three farmers and no warriors, neither the farmer pair nor the warrior pair was allowed, so the army stayed at zero.
- **The loop was too restrictive.** Several conditions had to hold at once, so a spawn would often fail even when wheat and fed villagers were available.
- **The Dragon was never damaged.** With no warriors, nobody attacked, and the 5-per-step regeneration cancelled any damage that did get through.

**What changed:**
1. **Eating is unchanged.** Villagers hungry for 3 or more steps eat, most hungry first, capped by wheat in stock. This keeps every villager under the 6-step starvation limit.
2. **Warrior recovery takes priority.** If no warriors exist, the next available pair of fed villagers is spawned as warriors (12 wheat), ignoring the farm reserve. This is the fix for the "no warriors" violations.
3. **Early farmer economy.** Before step 12, while there are fewer than 6 farmers, fed farmer pairs are spawned for 10 wheat. Each farmer produces 5 wheat per step, which pays for warriors later.
4. **Warrior spawns with a farm guard.** Otherwise, warrior pairs cost 12 wheat. Farmers are used as spawners only when a farmer would still remain on the farm. Otherwise, warriors are used.
5. **Every fed villager with HP ≥ 2 attacks.** Dragon damage is what wins the game, and regeneration only stops if the attack continues, so the Cave gets all fed villagers.
6. **Cave return rule.** Villagers hungry for 3 or more steps, or at HP ≤ 1, go back to the Village.
7. **Full assignment every step.** Each component is assigned exactly once per call, because group membership is not kept between steps.

I have not been able to run the tests or the simulation on this version, so the results may still differ.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior recovery first, farmer-first economy early, then warrior pairs.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - spawn warrior (forced): if no warriors exist, spawn warriors from fed villagers
      - spawn farmer (early economy): fed farmer pairs for 10 wheat
      - spawn warrior: fed pairs for 12 wheat, farmers used only if one stays farming
      - cave: fed villagers with hp >= 2
      - farm: everyone else

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    FED_MAX_STEPS = 2
    FARMER_COST = 10
    WARRIOR_COST = 12
    ECONOMY_STEPS = 12
    TARGET_FARMERS = 6
    MIN_HP_TO_ATTACK = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        farmers_total = len(environment.farmers)
        warriors_total = len(environment.warriors)

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn pairs from fed villagers (unused ones only)
        used = set()
        spawn_groups = []          # list of (group_id, [c1, c2])
        new_farmers = 0
        new_warriors = 0
        economy = step < self.ECONOMY_STEPS

        def fed(role):
            return sorted(
                [c for c in pool if c.role == role
                 and c.steps_since_meal <= self.FED_MAX_STEPS and id(c) not in used],
                key=lambda c: c.steps_since_meal,
            )

        while True:
            fed_f = fed("Farmer")
            fed_w = fed("Warrior")
            farmers_pool_free = sum(1 for c in pool
                                    if c.role == "Farmer" and id(c) not in used)
            no_warriors = (warriors_total + new_warriors) == 0

            choice = None
            if no_warriors and wheat_left >= self.WARRIOR_COST:
                # Recovery: any two fed villagers become warriors, farm guard ignored
                cands = fed_w + fed_f
                if len(cands) >= 2:
                    choice = ("spawn warrior", self.WARRIOR_COST, cands[:2])

            if choice is None and economy and wheat_left >= self.FARMER_COST \
                    and farmers_total + new_farmers < self.TARGET_FARMERS \
                    and len(fed_f) >= 2:
                choice = ("spawn farmer", self.FARMER_COST, fed_f[:2])

            if choice is None and wheat_left >= self.WARRIOR_COST:
                # Prefer farmers as spawners only if one farmer keeps farming
                if len(fed_f) >= 2 and farmers_pool_free - 2 >= 1:
                    choice = ("spawn warrior", self.WARRIOR_COST, fed_f[:2])
                elif len(fed_w) >= 2:
                    choice = ("spawn warrior", self.WARRIOR_COST, fed_w[:2])
                elif len(fed_w) + len(fed_f) >= 2 and farmers_pool_free - 2 >= 1:
                    choice = ("spawn warrior", self.WARRIOR_COST, (fed_w + fed_f)[:2])

            if choice is None:
                break

            group, cost, pair = choice
            spawn_groups.append((group, pair))
            for c in pair:
                used.add(id(c))
            wheat_left -= cost
            if group == "spawn farmer":
                new_farmers += 2
            else:
                new_warriors += 2

        # 3) Remaining villagers: fed ones with enough hp attack, the rest farm
        cave_list = []
        farm_list = []
        for c in pool:
            if id(c) in used:
                continue
            if (c.steps_since_meal <= self.FED_MAX_STEPS
                    and c.hp >= self.MIN_HP_TO_ATTACK):
                cave_list.append(c)
            else:
                farm_list.append(c)

        # Every component gets exactly one assignment
        for c in eat_list:
            environment.assign_group(c, "eat")
        for group, pair in spawn_groups:
            for c in pair:
                environment.assign_group(c, group)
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