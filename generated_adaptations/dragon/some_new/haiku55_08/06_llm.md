## Diagnosis

The remaining failures are all in the required end-of-game test: the Dragon is not killed within 30 steps. The win rate is 33%, so the attack is too slow and too fragile in many runs.

Two causes stand out:

1. **Too few attackers.** The target of 8 warriors is low. Each warrior attacks for 3 damage, and the Dragon regenerates 5 HP per step when unattacked. Warriors also spend time eating, so the effective attack rate is well below the headcount.
2. **Spawning is too conservative.** Spawns are capped at 8 total warriors, and farmers are sometimes all tied up in spawn pairs, which leaves no one farming. That can starve the economy or stall warrior production.

## Revised strategy

**Village**
- **Eat first:** any villager with `steps_since_meal >= 2` eats while wheat lasts.
- **Spawn aggressively from step 1:** farmers form pairs for "spawn warrior" whenever wheat covers 12 per warrior. The target is raised to 12 warriors. One farmer stays on the farm when wheat is low, so food income continues.
- **Attack force:** every healthy, fed warrior (HP ≥ 3) goes to the cave. Everyone else farms.

**Cave**
- Warriors with `steps_since_meal >= 3`, or HP ≤ 2, return to eat.
- All other warriors attack. This keeps the Dragon under attack on almost every step, which prevents its regeneration from offsetting damage.
- Farmers never enter the cave.

The larger force, earlier spawning, and fewer idle warriors should bring the kill time down and raise the win rate. The 3-step cave limit keeps the 6-step starvation rule with a margin.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Aggressive warrior-focused strategy:
      - Feed anyone who has not eaten for 2+ steps (margin under the 6-step starvation limit).
      - Spawn warriors from pairs of farmers from the start, up to a large army,
        keeping one farmer on the farm when wheat is scarce.
      - Healthy, fed warriors attack in the Cave; they return to eat after 3 steps
        without a meal or when badly wounded.
      - Farmers never fight; they farm.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= 2
    CAVE_EXIT_THRESHOLD = 3    # cave: return to village when steps_since_meal >= 3
    MIN_HP_TO_ATTACK = 3       # warriors with <= 2 HP retreat
    WARRIOR_COST = 12
    FARMER_RESERVE_WHEAT = 24  # below this, keep one farmer farming
    TARGET_WARRIORS = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = environment.farm.wheat
        n_warriors = len(environment.warriors)

        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        rest = [c for c in components if c.steps_since_meal < self.EAT_THRESHOLD]

        assigned = set()

        # 1) Eat (each meal consumes 1 wheat)
        for c in hungry:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

        # 2) Spawn warriors from pairs of non-hungry farmers
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors_here = [c for c in rest if c.role == "Warrior"]

        # Keep at least one farmer working when wheat is low, so food income continues.
        spawn_farmers = list(farmers)
        if budget < self.FARMER_RESERVE_WHEAT and len(spawn_farmers) > 0:
            spawn_farmers = spawn_farmers[:-1]

        # If no warriors exist at all, allow warriors to be used as spawn pairs too.
        spawn_pool = spawn_farmers
        if n_warriors == 0:
            spawn_pool = spawn_pool + warriors_here

        want_new = max(0, self.TARGET_WARRIORS - n_warriors)
        num_spawns = min(len(spawn_pool) // 2, budget // self.WARRIOR_COST, want_new)

        for c in spawn_pool[: 2 * num_spawns]:
            environment.assign_group(c, "spawn warrior")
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