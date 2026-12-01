## Revised strategy: revert to the best measured configuration

The last change moved farmer commitment to 70 HP and lowered the wheat margin to 2. That dropped the simulated win rate from 33% to 0%. Farmers at 70 HP committed too early, which cut wheat income and left too few meals for the attackers, so the Dragon regenerated faster than it was damaged.

This version restores the parameters that produced the 33% win rate and passed the wheat and starvation checks:

- **Farmer commitment at 40 HP** with a wheat margin of 4 above next step's meals.
- **Warrior spawning until step 24**, while wheat covers the 12-wheat cost plus next step's meals.
- **Feeding at 2 steps without a meal**, hungriest first, within the wheat budget.
- **Return from the Cave at 3 steps without a meal**, or at 1 HP. A Dragon hit deals 1 damage to everyone in the Cave, so these villagers would otherwise be lost.
- **Continuous attacks.** Warriors attack every step they are healthy, which prevents the Dragon's 5 HP regeneration.

I have not run the simulator, so this is the configuration that measured best so far, not a verified fix for the remaining failures. Only the win condition still fails in these runs. Improving it further would need measured data on how many attackers the game needs by step 30, so the next experiment should vary `FARMER_JOIN_DRAGON_HP` between 40 and 55 while keeping the wheat margin at 4.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Sustained Warrior strike with budgeted feeding.

    Village:
      - Feed villagers at FEED_THRESHOLD steps without a meal, hungriest first,
        never exceeding available wheat.
      - Spawn Warriors from pairs of fed Farmers while wheat covers the cost
        plus the meals due next step.
      - Fed Warriors go to the Cave. Farmers join the Cave only in the late
        finishing phase (Dragon HP low and wheat comfortable); otherwise they farm.
    Cave:
      - Attackers attack every step (keeps the Dragon from regenerating).
      - Villagers at RETURN_THRESHOLD steps without a meal, or with HP <= 1,
        return to the Village.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2        # feed in the Village at this many steps without a meal
    RETURN_THRESHOLD = 3      # leave the Cave at this hunger level
    MIN_HP_TO_FIGHT = 2       # below this, a villager retreats
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 24    # late Warriors cannot contribute enough damage in time
    FARMER_JOIN_DRAGON_HP = 40
    FARMER_JOIN_MARGIN = 4    # wheat margin above next step's meals

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        assigned = {}

        # 1) Feeding: hungriest first, limited by wheat.
        by_hunger = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in by_hunger:
            if c.steps_since_meal >= self.FEED_THRESHOLD and budget >= 1:
                assigned[id(c)] = "eat"
                budget -= 1

        not_fed = [c for c in components if id(c) not in assigned]

        # 2) Reserve: meals due next step among those not fed this step.
        due_next_step = sum(
            1 for c in not_fed if c.steps_since_meal + 1 >= self.FEED_THRESHOLD
        )

        # 3) Spawn a Warrior from two fed Farmers if the reserve still holds.
        spawners = [c for c in not_fed
                    if c.role == "Farmer" and c.steps_since_meal < self.FEED_THRESHOLD]
        if (step < self.SPAWN_CUTOFF_STEP
                and len(spawners) >= 2
                and budget - self.WARRIOR_COST >= due_next_step):
            for c in spawners[:2]:
                assigned[id(c)] = "spawn warrior"
            budget -= self.WARRIOR_COST

        # 4) Strike or farm for everyone else.
        dragon_hp = environment.dragon.hp
        farmers_can_join = (dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                            and budget >= due_next_step + self.FARMER_JOIN_MARGIN)
        for c in components:
            if id(c) in assigned:
                continue
            fed_soon = c.steps_since_meal < self.FEED_THRESHOLD
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT and fed_soon:
                assigned[id(c)] = "cave"
            elif (c.role == "Farmer" and farmers_can_join
                  and c.hp > self.MIN_HP_TO_FIGHT and fed_soon):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp <= 1:
                environment.assign_group(c, "village")
            elif c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT:
                environment.assign_group(c, "attack")
            elif (c.role == "Farmer" and dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                  and c.hp >= self.MIN_HP_TO_FIGHT):
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```