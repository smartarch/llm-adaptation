## Revised strategy: Warrior-first spawning from farmers, with full cave attacks

**What was wrong in the last version:**
- **The win condition failed in every run.** The Dragon was not killed within 30 steps, and in several runs no warriors existed for many steps.
- **Spawn rules were too layered.** The farm-reserve, economy-phase, and per-villager meal reserve checks often blocked spawns that were affordable, so the army stayed small or empty.
- **The spawn model was misread.** Spawn-group members remain villagers and are not consumed. Their only cost is one step of not farming, so holding back a "farm reserve" was unnecessary.

**What changed:**
1. **Eating is wheat-capped.** Villagers hungry for 3 or more steps eat first, most hungry first. If wheat is plentiful, villagers at 2 steps also eat, which adds margin against the 6-step starvation limit.
2. **Warrior recovery comes first.** If no warriors exist, any two fed villagers are spawned into warriors for 12 wheat.
3. **Warriors are the default spawn.** Each pair costs 12 wheat, checked against wheat left after meals. Fed farmers are used as spawners first, because their attack is weakest and their farming loss is one step.
4. **Full cave force.** All fed villagers with HP ≥ 2 attack, including farmers. The Dragon regenerates only in steps without an attack, so continuous pressure matters more than keeping farmers safe.
5. **Cave return rule.** Villagers hungry for 3 or more steps, or with HP ≤ 1, return to the Village to eat.
6. **Full assignment every step.** Each component receives exactly one group in every call, because group membership is not kept between steps.

I have not run the tests or the simulation on this version, so its results are unverified.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior-first spawning and a full cave force.

    Village:
      - eat: villagers hungry for >= 3 steps (and 2 steps when wheat is plentiful),
             most hungry first, capped by wheat in stock
      - spawn warrior: pairs of fed villagers (farmers first) for 12 wheat;
                       if no warriors exist, spawning happens regardless of the farm
      - cave: fed villagers (steps <= 2, hp >= 2)
      - farm: everyone else

    Cave:
      - village: hungry (>= 3 steps) or nearly dead (hp <= 1)
      - attack: everyone else
    """

    EAT_THRESHOLD = 3
    EAT_EARLY_THRESHOLD = 2
    FED_MAX_STEPS = 2
    WARRIOR_COST = 12
    MIN_HP_TO_ATTACK = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total = len(components)
        warriors_total = len(environment.warriors)

        # 1) Eat: most hungry first, capped by wheat in stock
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        if wheat > total + len(hungry):
            # plenty of wheat: also feed villagers who are getting close
            hungry += [c for c in components
                       if c.steps_since_meal == self.EAT_EARLY_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        eat_list = hungry[:max(0, int(wheat))]
        eat_ids = {id(c) for c in eat_list}
        wheat_left = wheat - len(eat_list)

        pool = [c for c in components if id(c) not in eat_ids]

        # 2) Spawn warriors from fed villagers, farmers first
        fed = sorted(
            [c for c in pool if c.steps_since_meal <= self.FED_MAX_STEPS],
            key=lambda c: (c.role != "Farmer", c.steps_since_meal),
        )

        spawn_groups = []
        used = set()
        new_warriors = 0
        while len(fed) - len(used) >= 2:
            if wheat_left < self.WARRIOR_COST:
                break
            free = [c for c in fed if id(c) not in used]
            pair = free[:2]
            # Recovery: with no warriors anywhere, spawn regardless of anything else.
            # Otherwise only spawn if the pair still leaves at least one villager
            # that is not spawning (so the Village is never fully idle).
            if warriors_total + new_warriors == 0 or len(free) - 2 >= 1:
                spawn_groups.append(pair)
                for c in pair:
                    used.add(id(c))
                wheat_left -= self.WARRIOR_COST
                new_warriors += 2
            else:
                break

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
        for pair in spawn_groups:
            for c in pair:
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