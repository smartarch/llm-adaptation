## Diagnosis

The remaining failures are all "the Dragon must be killed" by the end of the game. The rules are being followed, so the problem is speed. The previous version had two weaknesses:

1. **Too little damage, too late.** It spawned warriors only when wheat exceeded the cost plus reserve, and it used farmers as spawners, which removed them from wheat production. Wheat stayed low, so few warriors appeared.
2. **No early economy investment.** A farmer costs 10 wheat and produces 5 per step, so it pays for itself within about two steps. Spawning farmers early builds the wheat income that later funds warriors.

## Revised strategy

- **Feeding (unchanged in principle).** Villagers with `steps_since_meal >= 3` eat, most-starved first, limited by available wheat. Unfed villagers keep their place in the pipeline so they are never double-assigned or starved by a wheat shortage.
- **Reserve.** Wheat for next step's meals is set aside before any spawning, so the environment does not reject meal assignments.
- **Economy first.** In the early game (steps 1 to 10), while fewer than 4 farmers exist, idle farmers spawn new farmers whenever wheat covers the cost plus reserve.
- **Damage later.** Once the economy is established, idle farmers spawn warriors (12 wheat each), and spawns repeat as long as wheat and farmers allow.
- **Keep a farming core.** At least one farmer always stays on the farm, so wheat income never drops to zero.
- **Endgame push.** From step 20 onward, idle farmers also join the attack, since wheat matters less when the 30-step limit is close.
- **Cave.** Villagers with `steps_since_meal <= 2` attack. Anyone at 3 or more returns to the village to eat.
- **Full assignment.** Every component is assigned exactly once at the end of each call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    EAT_THRESHOLD = 3          # village: eat when steps_since_meal >= this
    CAVE_ATTACK_LIMIT = 2      # cave: attack while steps_since_meal <= this
    FARMER_COST = 10
    WARRIOR_COST = 12
    EARLY_FARMER_TARGET = 4    # build wheat economy before warriors
    EARLY_STEP_LIMIT = 10      # economy phase ends after this step
    ENDGAME_STEP = 20          # from here on, farmers also attack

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
        next_needs = sum(1 for c in rest if c.steps_since_meal >= 2)
        next_needs += sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.location == "Cave" and v.steps_since_meal >= 2
        )

        # 3) Spawning. Farmers are the spawners; keep at least one farmer farming.
        total_farmers = len(environment.farmers)
        spawn_pool = list(farmers)
        while len(spawn_pool) >= 2 and environment.dragon.hp > 0:
            budget = wheat - next_needs
            early = step <= self.EARLY_STEP_LIMIT and total_farmers < self.EARLY_FARMER_TARGET

            if early and budget >= self.FARMER_COST:
                cost, group = self.FARMER_COST, "spawn farmer"
            elif budget >= self.WARRIOR_COST:
                cost, group = self.WARRIOR_COST, "spawn warrior"
            else:
                break

            # Leave at least one farmer on the farm for wheat income.
            if len(spawn_pool) - 2 < 1:
                break

            for c in spawn_pool[:2]:
                assignment[c] = group
            spawn_pool = spawn_pool[2:]
            wheat -= cost
            total_farmers += 1 if group == "spawn farmer" else 0
            # Keep the spawn-pool accounting consistent with the removals below.
            farmers = [c for c in farmers if c not in assignment]

        farmers = [c for c in farmers if c not in assignment]

        # 4) Warriors fight in the cave.
        for c in warriors:
            assignment[c] = "cave"

        # 5) Remaining farmers: farm, or attack in the endgame.
        for c in farmers:
            if step >= self.ENDGAME_STEP:
                assignment[c] = "cave"
            else:
                assignment[c] = "farm"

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