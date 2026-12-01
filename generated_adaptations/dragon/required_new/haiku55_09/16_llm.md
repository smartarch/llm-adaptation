## Revised strategy: continuous warrior strike with a short feeding loop

The alternating-halves version dropped the win rate to 0%, so I'm reverting it. Splitting the Warriors slowed the damage, and the staggered trips did not reliably keep meals on schedule. I also have not verified the new version against the simulator or the unit tests.

The rules suggest a simpler approach. Wheat is not the bottleneck: each farmer makes 5 wheat per step, and a meal costs 1. Dealing 100 damage in 30 steps needs many Warrior attacks, and the Dragon regenerates 5 HP whenever the Cave is empty. The plan:

- **Feed on every return.** Any villager in the Village with at least one step since its last meal eats, hungriest first, within the wheat budget. Feeding is cheap, so each Warrior returns with a short hunger count.
- **Strike in short tours.** A fed Warrior (`steps_since_meal == 0`) goes to the Cave and attacks each step. It returns once its hunger reaches 3, which leaves margin under the 6-step starvation limit for the trip home and the meal.
- **Keep the Dragon engaged.** Warriors that are fed and healthy attack in the Cave, and healthy Warriors stay in the Cave until they are due for a meal. This keeps at least one attacker in the Cave for most steps, which blocks the Dragon's regeneration.
- **Farmers farm.** Farmers keep producing wheat, which funds meals and spawns.
- **Spawn early.** Warriors are spawned from pairs of farmers while wheat covers the 12-wheat cost plus one meal per villager, until step 20. A Warrior spawned by then still has time to deal damage.
- **Retreat.** Villagers in the Cave with 2 HP or less leave, since a Dragon hit deals 1 damage to everyone there.

If the win rate remains low, the next step is to log per-step Dragon HP, attacker count, and wheat in the simulator to find where the damage stops.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Continuous Warrior strike with frequent feeding.

    Village:
      - Feed every villager with steps_since_meal >= 1, hungriest first,
        limited by wheat (a meal costs 1 wheat).
      - Spawn Warriors from two farmers while wheat covers the cost plus a
        meal for every villager, until SPAWN_CUTOFF_STEP.
      - Fed, healthy Warriors (steps_since_meal == 0) go to the Cave.
      - Everyone else farms.
    Cave:
      - Healthy Warriors attack every step.
      - Warriors at RETURN_THRESHOLD steps without a meal, or with HP <= 2,
        return to the Village.
    Every component is assigned exactly once in every step.
    """

    RETURN_THRESHOLD = 3       # leave the Cave when hunger reaches this level
    MIN_HP_TO_FIGHT = 3        # retreat at or below HP 2 (a Dragon hit deals 1)
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        assigned = {}

        # 1) Feeding: hungriest first, limited by wheat.
        by_hunger = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in by_hunger:
            if c.steps_since_meal >= 1 and budget >= 1:
                assigned[id(c)] = "eat"
                budget -= 1

        not_fed = [c for c in components if id(c) not in assigned]

        # 2) Spawning: keep one meal in reserve for every villager.
        spawners = [c for c in not_fed if c.role == "Farmer"]
        if (step < self.SPAWN_CUTOFF_STEP
                and len(spawners) >= 2
                and budget - self.WARRIOR_COST >= len(components)):
            for c in spawners[:2]:
                assigned[id(c)] = "spawn warrior"
            budget -= self.WARRIOR_COST

        # 3) Strike or farm for everyone else.
        for c in components:
            if id(c) in assigned:
                continue
            if (c.role == "Warrior"
                    and c.hp >= self.MIN_HP_TO_FIGHT
                    and c.steps_since_meal == 0):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in components:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD or c.hp < self.MIN_HP_TO_FIGHT:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```