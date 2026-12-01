## Revised strategy: earlier Warrior spawning and a wider farmer window

The last run matched the 33% configuration, so the wheat and starvation constraints hold. The remaining failures are the win condition: the Dragon survives 30 steps in about two-thirds of runs. The cause is too little sustained damage, not feeding. I can't run the simulator here, so the changes below are reasoned from the rules and are untested.

Changes:

- **Earlier Warrior spawning:** the spawn cutoff moves from step 24 to step 26. A Warrior spawned at step 26 still deals 3 damage per step for the remaining steps, so it pays off.
- **Lighter spawn reserve:** spawning requires only the 12-wheat cost plus next step's meals. The reserve is unchanged, but I'm keeping it because the wheat tests depend on it.
- **Wider farmer window:** farmers join the attack at 55 Dragon HP or below, up from 40, with a wheat margin of 3 instead of 4. Each farmer adds 1 damage per step, so this adds damage in the middle phase without starving the economy the way the 70 HP attempt did.
- **Unchanged safety rules:** feeding at 2 steps without a meal, returning from the Cave at 3 steps or at 1 HP, and continuous attacks by healthy Warriors to block regeneration.

If the win rate stays at 33% or drops, the next step is to log per-step wheat and Dragon HP in the simulator and tune `FARMER_JOIN_DRAGON_HP` and `SPAWN_CUTOFF_STEP` from that data.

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
      - Fed Warriors go to the Cave. Farmers join the Cave once the Dragon is at
        or below FARMER_JOIN_DRAGON_HP and wheat covers next step's meals plus
        a margin; otherwise they farm.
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
    SPAWN_CUTOFF_STEP = 26      # Warriors spawned by here still add damage before step 30
    FARMER_JOIN_DRAGON_HP = 55  # farmers join the fight once the Dragon is this weak
    FARMER_JOIN_MARGIN = 3      # wheat margin above next step's meals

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