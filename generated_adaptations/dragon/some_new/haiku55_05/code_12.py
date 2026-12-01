from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Spawn-first economy with full-strength cave pushes.

    Village:
      - eat: villagers hungry for >= 3 steps, most hungry first, capped by wheat
      - spawn farmer (early, until 4 farmers): pairs of fed farmers/villagers, 10 wheat
      - spawn warrior: pairs of fed villagers (farmers first), 12 wheat
      - cave: fed warriors (steps <= 2, hp >= 2); fed farmers too once the dragon is at <= 40 hp
      - farm: everyone else, always keeping at least one farmer working

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    CAVE_MAX_STEPS = 2
    FARMER_COST = 10
    WARRIOR_COST = 12
    TARGET_FARMERS = 4
    ECONOMY_STEPS = 15
    MIN_HP_WARRIOR = 2
    MIN_HP_FARMER = 3
    FARMER_ATTACK_HP_THRESHOLD = 40

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        farmers_total = len(environment.farmers)
        warriors_total = len(environment.warriors)
        total = farmers_total + warriors_total

        # 1) Eat: most hungry first, never more meals than wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn candidates: fed villagers, farmers first
        spawnable = sorted(
            [c for c in pool if c.steps_since_meal <= self.CAVE_MAX_STEPS],
            key=lambda c: (c.role != "Farmer", c.steps_since_meal),
        )

        economy = (farmers_total < self.TARGET_FARMERS
                   and warriors_total > 0
                   and step < self.ECONOMY_STEPS)

        spawn_groups = []   # list of (group_id, [c1, c2])
        used = set()
        new_count = 0
        new_farmers = 0

        while True:
            cand = [c for c in spawnable if id(c) not in used]
            fcand = [c for c in cand if c.role == "Farmer"]

            if economy and len(fcand) >= 2 and farmers_total + new_farmers < self.TARGET_FARMERS:
                group, cost, pair = "spawn farmer", self.FARMER_COST, fcand[:2]
            elif len(cand) >= 2:
                group, cost, pair = "spawn warrior", self.WARRIOR_COST, cand[:2]
            else:
                break

            # Reserve one meal per villager (including the newly spawned ones)
            if wheat_left - cost < total + new_count + 2:
                break

            # Keep at least one farmer farming if any farmer is not eaten this step
            farmers_in_pool = sum(1 for c in pool if c.role == "Farmer")
            pair_farmers = sum(1 for c in pair if c.role == "Farmer")
            farmers_left_farming = farmers_in_pool - sum(
                1 for c in pool if c.role == "Farmer" and (id(c) in used))
            farmers_left_farming -= pair_farmers
            if farmers_in_pool > 0 and farmers_left_farming < 1:
                break

            spawn_groups.append((group, pair))
            for c in pair:
                used.add(id(c))
            wheat_left -= cost
            new_count += 2
            if group == "spawn farmer":
                new_farmers += 2

        # 3) Cave assignments: fed warriors attack; fed farmers join late in the fight
        dragon_hp = environment.dragon.hp
        cave_list = []
        farm_list = []
        for c in pool:
            if id(c) in used:
                continue
            fed = c.steps_since_meal <= self.CAVE_MAX_STEPS
            if c.role == "Warrior" and fed and c.hp >= self.MIN_HP_WARRIOR:
                cave_list.append(c)
            elif (c.role == "Farmer" and fed and c.hp >= self.MIN_HP_FARMER
                  and dragon_hp <= self.FARMER_ATTACK_HP_THRESHOLD):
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