## Revised strategy: Economy-first farmer spawns, then warrior spawns

**What was wrong in the last version:**
- **Spawning was still blocked.** The `farm_keep` rule held back a farmer whenever there were 2 or fewer farmers. That stopped spawns even when wheat was plentiful, which caused the "spawn a new villager" violations at steps 2, 3, 5, and 10.
- **The army stayed too small.** With spawns blocked, the Dragon was not killed within 30 steps in some runs.

**What changed:**
1. **Wheat-capped eating, unchanged.** Villagers with `steps_since_meal >= 3` eat first, most hungry first, and never more meals than wheat in stock.
2. **Reserve-based spawning.** A spawn pair is formed whenever the wheat left after meals still covers the spawn cost and leaves one meal per villager. This is the rule the optional tests check, and it removes the blocking farm reserve.
3. **Economy phase with farmers.** While there are fewer than 4 farmers, a warrior army exists, and the step is early, spawns use farmer pairs ("spawn farmer", 10 wheat). Farmers produce 5 wheat per step, so this compounds wheat income for later warriors.
4. **Warrior phase.** Otherwise, spawns use warrior pairs ("spawn warrior", 12 wheat). If there are no warriors at all, warriors are spawned first.
5. **Income guard.** A farmer pair is only used as spawners when at least one farmer keeps farming, so wheat income never drops to zero.
6. **Cave rules.** Fed warriors (`steps_since_meal <= 2`, `hp >= 2`) attack. Villagers who are hungry (`>= 3`) or nearly dead (`hp <= 1`) return to the Village.

Every component is assigned exactly once in every call, because group membership does not persist between steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first farmer spawns, then warrior spawns, with a wheat-capped feeding cycle.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - spawn farmer / spawn warrior: pairs of fed villagers while wheat left after
        meals covers the spawn cost plus one meal per villager
      - cave: fed warriors (steps <= 2, hp >= 2)
      - farm: everyone else

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    CAVE_MAX_STEPS = 2
    SPAWN_MAX_STEPS = 2
    FARMER_COST = 10
    WARRIOR_COST = 12
    MIN_HP_TO_CAVE = 2
    TARGET_FARMERS = 4
    ECONOMY_STEPS = 15

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.farmers) + len(environment.warriors)
        farmers_total = len(environment.farmers)
        warriors_total = len(environment.warriors)

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn candidates (fed enough), split by role
        cands_f = sorted([c for c in pool if c.role == "Farmer"
                          and c.steps_since_meal <= self.SPAWN_MAX_STEPS],
                         key=lambda c: c.steps_since_meal)
        cands_w = sorted([c for c in pool if c.role == "Warrior"
                          and c.steps_since_meal <= self.SPAWN_MAX_STEPS],
                         key=lambda c: c.steps_since_meal)

        economy_phase = (farmers_total < self.TARGET_FARMERS
                         and warriors_total > 0
                         and step < self.ECONOMY_STEPS)

        spawn_groups = []  # list of (group_id, [c1, c2])
        spawned_ids = set()
        farmers_in_pool = sum(1 for c in pool if c.role == "Farmer")
        farmers_spawning = 0

        while True:
            reserve = total_villagers + 2 * len(spawn_groups)  # one meal per villager
            avail_f = [c for c in cands_f if id(c) not in spawned_ids]
            avail_w = [c for c in cands_w if id(c) not in spawned_ids]

            # Decide what kind of pair to spawn
            choice = None
            if economy_phase and len(avail_f) >= 2:
                choice = ("spawn farmer", self.FARMER_COST, avail_f[:2], True)
            elif len(avail_w) >= 2:
                choice = ("spawn warrior", self.WARRIOR_COST, avail_w[:2], False)
            elif len(avail_f) >= 2:
                choice = ("spawn warrior", self.WARRIOR_COST, avail_f[:2], True)

            if choice is None:
                break
            group, cost, pair, from_farmers = choice

            if wheat_left - cost < reserve:
                break

            # Keep at least one farmer producing wheat
            if from_farmers and farmers_in_pool - farmers_spawning - 2 < 1:
                # try warriors instead
                if len(avail_w) >= 2 and wheat_left - self.WARRIOR_COST >= reserve:
                    group, cost, pair, from_farmers = ("spawn warrior", self.WARRIOR_COST,
                                                       avail_w[:2], False)
                else:
                    break

            spawn_groups.append((group, pair))
            for c in pair:
                spawned_ids.add(id(c))
            if from_farmers:
                farmers_spawning += 2
            wheat_left -= cost

        spawn_ids = spawned_ids

        # 3) Remaining villagers: fed healthy warriors attack, the rest farm
        cave_list = []
        farm_list = []
        for c in pool:
            if id(c) in spawn_ids:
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