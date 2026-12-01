## Revised strategy: Faster Warrior Turnover and Earlier Spawning

The last run still failed the required test: the Dragon survived all 30 steps. The optional tests show that Warriors were not being replaced fast enough, and wheat was sitting unused while spawn opportunities were skipped. The changes in this version:

1. **Spawn earlier and drop the large reserve.** A spawn needs only enough wheat for the 12-wheat cost, plus enough wheat left to feed starving villagers. The earlier `total_villagers` reserve blocked spawns that the optional constraints expected. Spawning stops after step 22, since a Warrior born later cannot deal enough damage before step 30.
2. **Keep attackers in the Cave.** Fed Warriors go to the Cave. Farmers farm, so wheat income continues, and they do not enter the fight.
3. **Shorter Cave stays with a safe margin.** Warriors attack while `steps_since_meal <= 2` and go back to eat at 3. Every villager still eats before the 6-step starvation limit, which covers the one-step trip in each direction.
4. **Weak Warriors withdraw at HP ≤ 2.** This keeps them alive to heal through eating, and it avoids losing them to the Dragon's counterattacks.
5. **Single assignment per component.** A dictionary maps each component to exactly one group, and `assign_group` is called once per component.

I could not run the simulator, so these parameters are a best estimate, not a verified fix.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this (starvation at 6)
    EAT_THRESHOLD = 2
    # Villagers with steps_since_meal at or below this count as fed
    FED_MAX = 1
    # Cave: attack while steps_since_meal is at or below this
    CAVE_ATTACK_MAX = 2
    # Cave: return to the Village at or above this
    CAVE_LEAVE_AT = 3
    # Warriors at or below this HP withdraw from the Cave
    WARRIOR_MIN_HP = 2
    # Farmers at or below this HP withdraw from the Cave
    FARMER_MIN_HP = 1
    # A Warrior spawned later cannot deal enough damage before the deadline
    SPAWN_LAST_STEP = 22
    MAX_WARRIORS = 20
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        num_warriors = len(environment.warriors)
        groups = {}  # id(component) -> group name; each component gets exactly one

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        for c in eaters:
            groups[id(c)] = "eat"
        wheat_left = wheat - len(eaters)

        # 2. Spawning: two fed farmers become a new Warrior whenever affordable
        fed_farmers = [c for c in components
                       if id(c) not in groups
                       and c.role == "Farmer" and c.steps_since_meal <= self.FED_MAX]
        can_spawn = (step <= self.SPAWN_LAST_STEP
                     and num_warriors < self.MAX_WARRIORS
                     and len(fed_farmers) >= 2
                     and wheat_left >= self.WARRIOR_COST)
        if can_spawn:
            for c in fed_farmers[:2]:
                groups[id(c)] = "spawn warrior"
            wheat_left -= self.WARRIOR_COST

        # 3. Everyone else: fed warriors attack, all other villagers farm
        for c in components:
            if id(c) in groups:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= self.FED_MAX:
                groups[id(c)] = "cave"
            else:
                groups[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, groups[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            weak = (c.hp <= self.WARRIOR_MIN_HP if c.role == "Warrior"
                    else c.hp <= self.FARMER_MIN_HP)
            if c.steps_since_meal >= self.CAVE_LEAVE_AT or weak:
                # Too hungry or too weak: return to the Village
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```