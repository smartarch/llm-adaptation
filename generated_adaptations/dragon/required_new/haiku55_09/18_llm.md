## Revised strategy: stagger Warriors by hunger and spawn in multiple pairs

Every recent version has failed the win condition, and the 0% result shows the last change made things worse. Rather than tune thresholds again, I'm changing the structure in three ways.

1. **Stagger by hunger, not by halves or by a fixed fresh-only rule.** Warriors leave for the Cave soon after eating (`steps_since_meal <= 1`) and return when hunger reaches 3. Because villagers were fed at different times, the groups naturally overlap, so the Cave usually has an attacker. This avoids the empty-Cave bursts of the all-at-once version and the constant churn of the previous one, which sent only fresh Warriors and so emptied the Cave every few steps.
2. **Spawn in multiple pairs per step.** The previous versions spawned at most one Warrior per step. Each pair of Farmers can now produce a Warrior while wheat covers the cost plus the next step's meals. More Warriors earlier means more damage per step for the remaining turns, which is the main lever for finishing within 30 steps.
3. **Farmers join the fight only late.** Farmers deal just 1 damage, so they join only when the Dragon is at 55 HP or less and wheat has a margin. Otherwise they keep producing wheat for meals and spawns.

Safety rules are unchanged: feed at 2 steps without a meal, return from the Cave at 3, and retreat at 2 HP or less. Villagers are never left unassigned.

I have not run the unit tests or the simulator, so the win rate is unverified. If the win rate stays low, the next thing to log is the per-step attacker count, Dragon HP, and wheat, to see whether the Cave is empty or wheat is running out.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Staggered Warrior strike with multi-pair spawning.

    Village:
      - Feed villagers at FEED_THRESHOLD steps without a meal, hungriest first,
        limited by wheat.
      - Spawn Warriors from pairs of fed Farmers, as many pairs as wheat allows
        (cost plus the meals due next step), until SPAWN_CUTOFF_STEP.
      - Warriors that were fed recently and are healthy go to the Cave.
        Their different feeding times stagger the groups, so the Cave usually
        keeps an attacker.
      - Farmers join the Cave only when the Dragon is weak and wheat has a margin.
    Cave:
      - Warriors attack until hunger reaches RETURN_THRESHOLD or HP runs low.
      - Farmers attack only late and when healthy; otherwise they wait in the Cave.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2           # feed in the Village at this many steps without a meal
    RETURN_THRESHOLD = 3         # leave the Cave at this hunger level
    FRESH_THRESHOLD = 1          # leave the Village for the Cave only when this fresh
    MIN_HP_TO_FIGHT = 3          # Warriors at or below HP 2 retreat (a Dragon hit deals 1)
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

        # 3) Spawn as many Warrior pairs as wheat allows, keeping the reserve.
        spawners = [c for c in not_fed
                    if c.role == "Farmer" and c.steps_since_meal < self.FEED_THRESHOLD]
        if step < self.SPAWN_CUTOFF_STEP:
            while (len(spawners) >= 2
                   and budget - self.WARRIOR_COST >= due_next_step):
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
            fresh = c.steps_since_meal <= self.FRESH_THRESHOLD
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT and fresh:
                assigned[id(c)] = "cave"
            elif (c.role == "Farmer" and farmers_can_join
                  and c.hp > self.MIN_HP_TO_FIGHT and fresh):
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