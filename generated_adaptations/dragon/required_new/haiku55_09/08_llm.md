## Revised strategy: earlier farmer commitment and a tighter spawn window

The last run passed the wheat and starvation checks in most configurations. Four runs still failed the win condition, and the simulated win rate was 33% at an average of 29 steps. The Dragon must lose 100 HP within 30 steps, so the bottleneck is total damage delivered early, not feeding.

Changes:

- **Earlier farmer commitment:** Farmers join the attack once the Dragon is at 70 HP or less, up from 40. Each farmer adds 1 damage per step, and the Dragon is still far from dead at that point, so the extra damage shortens the fight.
- **Lighter wheat reserve for farmers:** Farmers join when wheat covers next step's meals plus a margin of 2, down from 4. This keeps more hands on the Dragon while still funding meals.
- **Longer spawn window:** Warrior spawning continues until step 22. Each new warrior adds 3 damage per step for the remaining steps, so it still pays off this late.
- **Unchanged safety rules:** Feeding at 2 steps without a meal, returning from the Cave at 3, and retreating at 1 HP stay the same, so starvation limits are still respected.

I have not run the simulator, so these parameters are reasoned, not measured. If the win rate does not improve, the next thing to test is the farmer threshold.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Sustained Warrior strike with budgeted feeding and earlier farmer commitment.

    Village:
      - Feed villagers at FEED_THRESHOLD steps without a meal, hungriest first,
        never exceeding available wheat.
      - Spawn Warriors from pairs of fed Farmers while wheat covers the cost
        plus the meals due next step.
      - Fed Warriors go to the Cave. Farmers join the Cave once the Dragon is
        at or below FARMER_JOIN_DRAGON_HP and wheat covers next step's meals;
        otherwise they farm.
    Cave:
      - Attackers attack every step (keeps the Dragon from regenerating).
      - Villagers at RETURN_THRESHOLD steps without a meal, or with HP <= 1,
        return to the Village.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2          # feed in the Village at this many steps without a meal
    RETURN_THRESHOLD = 3        # leave the Cave at this hunger level
    MIN_HP_TO_FIGHT = 2         # below this, a villager retreats
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 22      # late Warriors still add damage if spawned by here
    FARMER_JOIN_DRAGON_HP = 70  # farmers commit earlier to shorten the fight
    FARMER_JOIN_MARGIN = 2      # wheat margin above next step's meals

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