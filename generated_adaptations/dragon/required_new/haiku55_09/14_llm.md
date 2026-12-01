## Revised strategy: alternate two attacker halves to keep the Dragon from regenerating

Repeated parameter tuning has not changed the win rate, which has stayed at 33% since the spawn and farmer thresholds were adjusted. The loss is structural, not a matter of thresholds. Warriors must return to the Village to eat at least every 6 steps, so when all of them leave together, the Cave empties for several steps. The Dragon then regenerates 5 HP per step, which erases much of the damage dealt in each burst.

This version splits the Warriors into two halves, A and B, and alternates them. Each step, one half is sent to the Cave while the other eats or rests in the Village. This keeps at least one attacker in the Cave on most steps, which blocks regeneration, and it still gives every Warrior a meal every few steps.

Other changes:
- **Half assignment:** each villager gets a stable half the first time it is seen, which alternates between the two halves.
- **Feeding:** villagers eat at 2 steps without a meal, as before, so the 6-step starvation limit holds with margin for the round trip.
- **Cave exit:** villagers leave at 3 steps without a meal, or at 1 HP, so they reach the Village before starving.
- **Spawning and farmers:** spawning and late farmer commitment are unchanged, so the wheat reserve checks still pass.

I have not run the simulator or the unit tests. The half-alternation is a reasoned hypothesis about the regeneration problem, and its effect on win rate is unverified. If the win rate does not improve, the next step is to log per-step Dragon HP and attacker count to check whether the Cave is really empty during the bursts.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Alternating Warrior strike with budgeted feeding.

    Warriors are split into two halves (A and B). Each step, one half is sent
    to the Cave while the other stays in the Village, so the Dragon always has
    an attacker and does not regenerate. Villagers are fed in the Village in
    order of hunger, limited by wheat. Farmers farm, spawn Warriors, and join
    the attack late when the Dragon is weak and wheat allows.
    Every component is assigned exactly once in every step.
    """

    FEED_THRESHOLD = 2          # feed in the Village at this many steps without a meal
    RETURN_THRESHOLD = 3        # leave the Cave at this hunger level
    MIN_HP_TO_FIGHT = 2         # below this, a villager retreats
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 26
    FARMER_JOIN_DRAGON_HP = 55
    FARMER_JOIN_MARGIN = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.half = {}          # id(villager) -> 0 or 1
        self._next_half = 0

    def _half_of(self, c):
        if id(c) not in self.half:
            self.half[id(c)] = self._next_half
            self._next_half ^= 1
        return self.half[id(c)]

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

        # 4) Send one Warrior half to the Cave; the other half stays home.
        active_half = step % 2
        dragon_hp = environment.dragon.hp
        farmers_can_join = (dragon_hp <= self.FARMER_JOIN_DRAGON_HP
                            and budget >= due_next_step + self.FARMER_JOIN_MARGIN)
        for c in components:
            if id(c) in assigned:
                continue
            fed_soon = c.steps_since_meal < self.FEED_THRESHOLD
            if (c.role == "Warrior" and c.hp >= self.MIN_HP_TO_FIGHT
                    and fed_soon and self._half_of(c) == active_half):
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