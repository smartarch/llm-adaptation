## Revised strategy: all-in Warrior strike, returns timed to the starvation limit

The 33% runs still fail the win condition, and the 0% runs show that the recent structural changes (alternating halves, fresh-only dispatch) made things worse. This version goes back to the simplest structure that kept every villager alive and returned the 33% win rate, and changes one thing: it lets Warriors stay in the Cave longer, up to the starvation limit, instead of returning early.

- **Feeding:** villagers eat at 2 steps without a meal, hungriest first, within the wheat budget. Eating is the only way to reset hunger, so this threshold leaves margin under the 6-step limit.
- **Warrior dispatch:** every healthy Warrior that has eaten recently (`steps_since_meal <= 1`) goes to the Cave. Warriors that are already in the Cave keep attacking.
- **Cave return:** Warriors go back to the Village at 4 steps without a meal, or at 2 HP or less. Staying longer means more attack steps per trip, and returning at 4 still leaves 2 steps to reach and eat in the Village.
- **Spawning:** Warriors are spawned from pairs of Farmers until step 22, as many pairs as wheat allows after the next step's meals are reserved.
- **Farmers:** they farm, and join the Cave only when the Dragon is at 55 HP or less and wheat has a margin of 3.

Every component is assigned exactly once in every step. I have not run the unit tests or the simulator, so the win rate is unverified. The 4-step return threshold is the main change to check: if starvation failures appear, drop it back to 3. If the win condition still fails, the next thing to log is per-step Dragon HP, the number of attackers in the Cave, and wheat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    All-in Warrior strike with longer Cave stays.

    Village:
      - Feed villagers at FEED_THRESHOLD steps without a meal, hungriest first,
        limited by wheat.
      - Spawn Warriors from pairs of fed Farmers while wheat covers the cost
        plus the meals due next step, until SPAWN_CUTOFF_STEP.
      - Healthy Warriors that ate recently go to the Cave. Farmers join the
        Cave only when the Dragon is weak and wheat has a margin.
    Cave:
      - Healthy Warriors keep attacking until RETURN_THRESHOLD steps without a
        meal or HP drops to MIN_HP_TO_FIGHT - 1.
      - Farmers attack late when the Dragon is weak; otherwise they wait.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2          # feed in the Village at this many steps without a meal
    RETURN_THRESHOLD = 4        # leave the Cave at this hunger level (must reach a meal in time)
    DISPATCH_THRESHOLD = 1      # send to the Cave only if fed this recently
    MIN_HP_TO_FIGHT = 3         # Warriors at or below HP 2 retreat (a Dragon hit deals 1)
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 22
    FARMER_JOIN_DRAGON_HP = 55
    FARMER_JOIN_MARGIN = 3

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

        # 3) Spawn Warrior pairs while wheat covers cost plus the reserve.
        spawners = [c for c in not_fed
                    if c.role == "Farmer" and c.steps_since_meal < self.FEED_THRESHOLD]
        if step < self.SPAWN_CUTOFF_STEP:
            while len(spawners) >= 2 and budget - self.WARRIOR_COST >= due_next_step:
                pair = spawners[:2]
                spawners = spawners[2:]
                for c in pair:
                    assigned[id(c)] = "spawn warrior"
                budget -= self.WARRIOR_COST

        # 4) Strike or farm for everyone else.
        dragon_hp = environment.dragon.hp
        farmers_can_join = (dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                            and budget >= due_next_step + self.FARMER_JOIN_MARGIN)
        for c in components:
            if id(c) in assigned:
                continue
            recently_fed = c.steps_since_meal <= self.DISPATCH_THRESHOLD
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT and recently_fed:
                assigned[id(c)] = "cave"
            elif (c.role == "Farmer" and farmers_can_join
                  and c.hp > self.MIN_HP_TO_FIGHT and recently_fed):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp < self.MIN_HP_TO_FIGHT:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            elif (c.role == "Farmer" and dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                  and c.hp >= self.MIN_HP_TO_FIGHT):
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```