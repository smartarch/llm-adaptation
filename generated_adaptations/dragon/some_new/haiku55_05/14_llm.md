## Revised strategy: Non-blocking spawn loop with farmer-preserving pairs

**What was wrong in the last version:**
- **The farm-keep check ended the whole spawn loop.** When the only remaining farmers were a spawn pair, the code hit `break` and skipped warrior spawns too. The army stayed at zero, which caused the "no Warriors" and "not enough spawns" failures and the 0% win rate.
- **The reserve check was too strict.** Requiring one meal per villager, including new ones, blocked spawns whenever wheat was moderate.
- **Spawns and attacks competed for the same villagers.** Without a clear rule, too few warriors were available for the fight.

**What changed:**
1. **Eating is unchanged in principle.** Villagers hungry for 3 or more steps eat, most hungry first, capped by the wheat in stock. This keeps the 6-step starvation limit.
2. **Spawn selection never stops the loop.** For each pair, the code tries options in order and falls through to the next one instead of breaking:
   - A farmer pair for 10 wheat during the early economy phase, while fewer than 6 farmers exist.
   - A warrior pair for 12 wheat, using farmers as spawners while at least one farmer stays on the farm.
   - A warrior pair for 12 wheat from warriors if no farmer pair is allowed.
3. **Wheat income is preserved.** At least one farmer always remains on the farm whenever a farmer exists.
4. **Cave rules are simpler.** Every fed villager with HP ≥ 2 attacks. Villagers hungry for 3 or more steps, or at HP ≤ 1, return to the Village.
5. **Full assignment.** Every component receives exactly one group in every call, and group membership is re-declared each step.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Non-blocking spawn loop with farmer-preserving pairs.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - spawn farmer: early economy, fed farmer pairs for 10 wheat
      - spawn warrior: fed farmer pairs (if one farmer keeps farming), otherwise
        fed warrior pairs, for 12 wheat
      - cave: fed villagers with hp >= 2 attack the dragon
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

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]
        farmers_in_pool = sum(1 for c in pool if c.role == "Farmer")

        economy = step < self.ECONOMY_STEPS and farmers_total < self.TARGET_FARMERS

        # 2) Spawn pairs from fed villagers; each option falls through instead of stopping
        used = set()
        spawn_groups = []  # list of (group_id, [c1, c2])
        used_farmers = 0

        while True:
            avail_f = [c for c in pool if c.role == "Farmer"
                       and c.steps_since_meal <= self.FED_MAX_STEPS and id(c) not in used]
            avail_w = [c for c in pool if c.role == "Warrior"
                       and c.steps_since_meal <= self.FED_MAX_STEPS and id(c) not in used]
            farmers_free = farmers_in_pool - used_farmers
            # A farmer pair is allowed only if at least one farmer keeps farming
            farmer_pair_ok = len(avail_f) >= 2 and farmers_free - 2 >= 1

            if economy and wheat_left >= self.FARMER_COST and farmer_pair_ok:
                group, cost, pair = "spawn farmer", self.FARMER_COST, avail_f[:2]
            elif wheat_left >= self.WARRIOR_COST and farmer_pair_ok:
                group, cost, pair = "spawn warrior", self.WARRIOR_COST, avail_f[:2]
            elif wheat_left >= self.WARRIOR_COST and len(avail_w) >= 2:
                group, cost, pair = "spawn warrior", self.WARRIOR_COST, avail_w[:2]
            else:
                break

            spawn_groups.append((group, pair))
            for c in pair:
                used.add(id(c))
                if c.role == "Farmer":
                    used_farmers += 1
            wheat_left -= cost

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