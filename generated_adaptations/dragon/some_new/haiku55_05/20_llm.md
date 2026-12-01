## Revised strategy: One spawn per pair, warriors attack, farmers produce

**What was wrong in the last version:**
- **Spawn accounting was wrong.** The spec says each pair of spawn-group villagers and its wheat produces **one** new villager. My code counted two new warriors per pair, so the warrior-recovery and farm-guard checks reasoned from wrong numbers. That is why "no Warriors" and "should spawn" violations kept appearing.
- **Farmers were sent to the Cave.** Farmers deal 1 damage, and the Dragon's 40% area attack hits them hard with only 4 HP. They contributed little damage and kept dying or starving.
- **Win rate stayed at 0%.** The army never grew fast enough to deal 100 damage within 30 steps.

**What changed:**
1. **Correct spawn accounting.** Each pair produces one villager, so the new-warrior count increases by 1 per pair.
2. **Farmers produce, warriors fight.** Farmers are the preferred spawners and stay in the Village. Warriors are the only villagers sent to the Cave, because they deal 3 damage per attack.
3. **Warrior spawns from farmer pairs.** Each step, while wheat covers 12 after meals, fed farmer pairs are spawned as warriors. At least one farmer always remains on the farm, so wheat income is kept.
4. **Early farmer growth.** During the first few steps, while there are fewer than 6 farmers and enough wheat, a farmer pair is spawned for 10 wheat. This compounds wheat income for the warrior phase.
5. **Warrior recovery.** If no warriors exist, a fed pair is spawned as warriors regardless of the farm guard.
6. **Eating and cave return.** Villagers hungry for 3 or more steps eat first, most hungry first, capped by wheat. Warriors in the Cave that reach hunger 3 or HP 1 return to the Village.
7. **Full assignment every step.** Each component gets exactly one group per call.

I have not run the tests or the simulation on this version, so the results are unverified.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Farmers produce and spawn, warriors fight.

    Village:
      - eat: hungry (>= 3 steps), most hungry first, capped by wheat
      - spawn farmer: early, while fewer than 6 farmers exist (10 wheat per new farmer)
      - spawn warrior: fed pairs (farmers first, keeping one farmer on the farm)
                       for 12 wheat per new warrior; warrior recovery when none exist
      - cave: fed warriors with hp >= 2
      - farm: everyone else

    Cave:
      - village: hungry (>= 3 steps) or hp <= 1
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    FED_MAX_STEPS = 2
    FARMER_COST = 10
    WARRIOR_COST = 12
    EARLY_STEPS = 6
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

        # 2) Spawns: each pair of fed villagers produces ONE new villager
        used = set()
        spawn_groups = []  # list of (group_id, [c1, c2])
        new_farmers = 0
        new_warriors = 0
        early = step < self.EARLY_STEPS

        def free_fed(role):
            return sorted(
                [c for c in pool if c.role == role
                 and c.steps_since_meal <= self.FED_MAX_STEPS and id(c) not in used],
                key=lambda c: c.steps_since_meal,
            )

        while True:
            fed_f = free_fed("Farmer")
            fed_w = free_fed("Warrior")
            farmers_free = sum(1 for c in pool
                               if c.role == "Farmer" and id(c) not in used)

            choice = None
            # Early economy: farmer pairs, while few farmers exist
            if (early and farmers_total + new_farmers < self.TARGET_FARMERS
                    and wheat_left >= self.FARMER_COST and len(fed_f) >= 2
                    and farmers_free - 2 >= 1):
                choice = ("spawn farmer", self.FARMER_COST, fed_f[:2])
                new_farmers += 1

            # Warrior recovery: no warriors anywhere, use any fed pair
            elif (warriors_total + new_warriors == 0
                  and wheat_left >= self.WARRIOR_COST
                  and len(fed_f) + len(fed_w) >= 2):
                cands = fed_f + fed_w
                choice = ("spawn warrior", self.WARRIOR_COST, cands[:2])
                new_warriors += 1

            # Main phase: warrior pairs, farmers as spawners while one farmer keeps farming
            elif wheat_left >= self.WARRIOR_COST:
                if len(fed_f) >= 2 and farmers_free - 2 >= 1:
                    choice = ("spawn warrior", self.WARRIOR_COST, fed_f[:2])
                    new_warriors += 1
                elif len(fed_w) >= 2:
                    choice = ("spawn warrior", self.WARRIOR_COST, fed_w[:2])
                    new_warriors += 1

            if choice is None:
                break

            group, cost, pair = choice
            spawn_groups.append((group, pair))
            for c in pair:
                used.add(id(c))
            wheat_left -= cost

        # 3) Remaining villagers: fed warriors with enough hp attack, the rest farm
        cave_list = []
        farm_list = []
        for c in pool:
            if id(c) in used:
                continue
            if (c.role == "Warrior"
                    and c.steps_since_meal <= self.FED_MAX_STEPS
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