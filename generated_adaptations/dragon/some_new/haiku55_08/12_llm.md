## Diagnosis

The two remaining failures are end-of-game tests for seed=3 and no_initial_warriors. The Dragon survives 30 steps in those runs, and the simulation win rate is 67%.

Three things slow the kill:

1. **Spawning is gated by a large wheat reserve.** The reserve equals the villager count, so when the army grows, each new warrior needs `12 + N` wheat. This delays the army exactly when it matters.
2. **Too many farmers.** Three farmers are more than the economy needs. Two farmers make 10 wheat per step, which covers feeding and warrior costs for this army size. Every extra farmer spawn delays a warrior.
3. **The warrior cap is too low.** Once 16 warriors exist, the army stops growing even when wheat is plentiful. The Dragon's 100 HP needs sustained pressure, and the cap should not limit it.

The cave rules stay as they were. Warriors attack until they are 3 steps from a meal or below 3 HP, which keeps the 6-step starvation limit with a margin.

## Revised strategy

- **Village:** feed the most-starved villagers first. Spawn at most one pair per step. Spawn a farmer pair only until there are 2 farmers, then spawn warrior pairs up to 20 warriors. Keep one meal of reserve per villager. Healthy, fed warriors go to the cave.
- **Cave:** warriors attack unless they are hungry or weak, in which case they return to the village. Farmers never enter the cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-light, warrior-heavy strategy:
      - Feed the most-starved villagers first (threshold 2 in the village).
      - Spawn at most one pair per step: a small farmer economy (2 farmers),
        then warrior pairs up to a large attacking force.
      - Keep one meal of wheat in reserve per villager when spawning.
      - Healthy, fed warriors attack in the Cave; they return to eat after 3 steps
        without a meal or when badly wounded.
      - Farmers never fight; they farm.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= 2
    CAVE_EXIT_THRESHOLD = 3    # cave: return to village when steps_since_meal >= 3
    MIN_HP_TO_ATTACK = 3       # warriors with < 3 HP retreat
    FARMER_COST = 10
    WARRIOR_COST = 12
    TARGET_FARMERS = 2
    TARGET_WARRIORS = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        total_villagers = n_farmers + n_warriors

        assigned = set()

        # 1) Feed the most-starved villagers first (each meal consumes 1 wheat)
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: c.steps_since_meal, reverse=True)
        for c in hungry:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # 2) Spawn at most one pair per step, keeping a reserve of one meal per villager
        rest = [c for c in components if id(c) not in assigned]
        farmers_rest = [c for c in rest if c.role == "Farmer"]
        reserve = total_villagers

        spawn_pair = None
        spawn_group = None
        if len(farmers_rest) >= 2:
            if n_farmers < self.TARGET_FARMERS and budget >= self.FARMER_COST + reserve:
                spawn_pair = farmers_rest[:2]
                spawn_group = "spawn farmer"
                budget -= self.FARMER_COST
            elif n_warriors < self.TARGET_WARRIORS and budget >= self.WARRIOR_COST + reserve:
                spawn_pair = farmers_rest[:2]
                spawn_group = "spawn warrior"
                budget -= self.WARRIOR_COST

        if spawn_pair is not None:
            for c in spawn_pair:
                environment.assign_group(c, spawn_group)
                assigned.add(id(c))

        # 3) Remaining villagers: fed, healthy warriors go to the cave; others farm
        for c in rest:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= self.MIN_HP_TO_ATTACK:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role != "Warrior":
                environment.assign_group(c, "village")
                continue

            needs_food = c.steps_since_meal >= self.CAVE_EXIT_THRESHOLD
            too_weak = c.hp < self.MIN_HP_TO_ATTACK

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```