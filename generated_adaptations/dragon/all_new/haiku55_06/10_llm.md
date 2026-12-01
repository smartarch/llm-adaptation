## Diagnosis

The required-constraint failures are the same as before: the dragon survives until step 30. The optional hints show two specific causes:

1. **Early spawning was too conservative.** The farmer-economy rule fired only in the first few steps and then stopped, and the 3-farmer guard blocked spawns when only two farmers existed.
2. **Spawn-group farmers were treated as scarce.** Spawning does not consume the spawners, so two farmers in the "spawn warrior" group can produce one warrior every step as long as wheat allows. The previous version rarely kept that loop running.

Since the win rate depends on damage per step (warriors deal 3 each, and the dragon regenerates 5 per step once attacked), the best move is to keep a standing pair of spawners and convert wheat into warriors as fast as possible.

## Revised strategy

- **Feeding is unchanged.** Villagers with `steps_since_meal >= 3` eat, most-starved first, limited by wheat.
- **Reserve first.** Wheat for next step's meals is set aside before any spawning, so the environment does not reject meal assignments.
- **Economy spawn in the first steps.** While the farmer count is below 5, and during steps 1 to 4, a pair of idle farmers spawns a farmer whenever wheat covers the cost plus reserve. Each farmer repays its 10 wheat within about two steps.
- **Warrior spawn loop.** After the economy phase, a pair of idle farmers spawns a warrior whenever wheat covers 12 plus reserve. The pair persists as spawners, so this runs every step.
- **Farm core.** Farmers not used as spawners stay on the farm. The spawning pair is always taken from the farmers, which keeps wheat income alive.
- **Warriors attack.** All idle warriors go to the cave.
- **Endgame farmers attack.** Remaining farmers join the cave only when the wheat bank covers the rest of the game, so they add damage without causing starvation.
- **Cave logic.** Villagers with `steps_since_meal <= 2` attack. Anyone at 3 or more returns to the village to eat.
- **Full assignment.** Every component is assigned exactly once per call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 3          # village: eat when steps_since_meal >= this
    CAVE_ATTACK_LIMIT = 2      # cave: attack while steps_since_meal <= this
    FARMER_COST = 10
    WARRIOR_COST = 12
    ECONOMY_STEP_LIMIT = 4     # early farmer spawns allowed up to this step
    ECONOMY_FARMER_TARGET = 5  # stop economy spawns once this many farmers exist
    MAX_STEPS = 30

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assignment = {}

        # 1) Meals: most-starved first, limited by available wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if wheat >= 1:
                assignment[c] = "eat"
                wheat -= 1

        rest = [c for c in components if c not in assignment]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2) Reserve wheat for meals due next step:
        #    village villagers that will be hungry, plus cave villagers returning.
        all_units = list(environment.warriors) + list(environment.farmers)
        reserve = sum(1 for c in rest if c.steps_since_meal >= 2)
        reserve += sum(1 for v in all_units
                       if v.location == "Cave" and v.steps_since_meal >= 2)

        total_farmers = len(environment.farmers)

        # 3) Spawning. A pair of farmers acts as a persistent spawner pair,
        #    so warriors can be produced every step while wheat lasts.
        if len(farmers) >= 2 and environment.dragon.hp > 0:
            spawners = farmers[:2]
            budget = wheat - reserve

            if (step <= self.ECONOMY_STEP_LIMIT
                    and total_farmers < self.ECONOMY_FARMER_TARGET
                    and budget >= self.FARMER_COST):
                group, cost = "spawn farmer", self.FARMER_COST
            elif budget >= self.WARRIOR_COST:
                group, cost = "spawn warrior", self.WARRIOR_COST
            else:
                group, cost = None, 0

            if group is not None:
                for c in spawners:
                    assignment[c] = group
                wheat -= cost
                if group == "spawn farmer":
                    total_farmers += 1

        farmers = [c for c in farmers if c not in assignment]

        # 4) Warriors always fight in the cave.
        for c in warriors:
            assignment[c] = "cave"

        # 5) Remaining farmers: attack only if the wheat bank covers the
        #    rest of the game (about one meal per villager every 3 steps).
        remaining = max(0, self.MAX_STEPS - step)
        needed_wheat = len(all_units) * remaining / 3.0
        bank_is_enough = (wheat - reserve) >= needed_wheat

        for c in farmers:
            assignment[c] = "cave" if bank_is_enough else "farm"

        # Every component is assigned exactly once.
        for c in components:
            environment.assign_group(c, assignment[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal <= self.CAVE_ATTACK_LIMIT:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```