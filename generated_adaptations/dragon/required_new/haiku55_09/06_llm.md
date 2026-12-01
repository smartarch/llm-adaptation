## Revised strategy: maximize sustained Dragon damage with a feeding rotation

The last report shows the wheat and starvation constraints now pass. The remaining failure is the win condition: the Dragon survives 30 steps. The previous version sent few villagers to attack and kept most Farmers on the farm, so total damage was too low. The Dragon also regenerates 5 HP per step whenever nobody attacks, so the Cave must have an attacker every step.

Changes:

- **Continuous attack:** Warriors attack every step they are in the Cave and healthy enough. Keeping at least one attacker active each step blocks the Dragon's regeneration.
- **Earlier and more Warriors:** Warrior spawning continues until step 24 while wheat covers the 12-wheat cost plus next step's meals. Spawning uses two fed Farmers as spawners.
- **Farmers join the fight late:** Farmers have only 1 damage, so they join the Cave only when the Dragon is at 40 HP or less and wheat covers the next step's meals. Before that, they farm to fund meals and spawning.
- **Feeding rotation:** Villagers are fed at 2 steps without a meal and return from the Cave at 3, so no one reaches the 6-step starvation limit.
- **Retreat rule:** Villagers with 1 HP or less leave the Cave. A Dragon hit deals 1 damage to everyone there, so they would die on the next hit.

I have not run the simulator, so the win rate is unverified. The parameters are tuned by reasoning, not measured.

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
    MIN_HP_TO_FIGHT = 2       # below this, a villager retreats (Dragon hit deals 1)
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 24    # late Warriors cannot contribute enough damage in time
    FARMER_JOIN_DRAGON_HP = 40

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
                            and budget >= due_next_step + 4)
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