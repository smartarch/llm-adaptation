## Diagnosis

The failing tests check that the game ends with the Dragon dead, and the simulation shows a 0% win rate. The old strategy has three problems:

1. **Too little damage.** Warriors leave the Cave at `steps_since_meal >= 3`, so each one attacks for only about 2 steps per cycle. Farmers are kept at home, and the Dragon's 100 HP needs about 3.3 damage per step over 30 steps.
2. **Regeneration.** The Dragon regenerates 5 HP per step with no attacker. When everyone leaves the Cave on the same step, the Dragon regenerates. The retreat logic does not prevent empty-Cave steps.
3. **Slow army growth.** Spawning waited until wheat was at least 14 and three farmers were free, so the army grew late.

## Revised strategy: staggered warrior rotation with early spawning

- **Village:**
  - Eat when `steps_since_meal >= 2`, so starvation never occurs.
  - Spawn warriors as early as possible: two farmers go to `"spawn warrior"` whenever wheat is at least 12 and at least two farmers are free. Each new warrior adds 3 damage per step for the rest of the fight.
  - Send any warrior with `steps_since_meal <= 1` to the Cave.
  - Send farmers to the Cave only in the final phase, when the Dragon is at 15 HP or less and the farmer is healthy and fed. Otherwise farmers keep producing wheat.
- **Cave:**
  - Retreat at `steps_since_meal >= 4`. A villager that ate in the Village can attack for about 3 steps, then travel home and eat again before reaching 6 steps without food.
  - Retreat farmers with `hp <= 1`.
  - Keep one attacker in the Cave if everyone would otherwise leave on the same step, so the Dragon never gets a free regeneration step. Choose the one with the lowest `steps_since_meal` to keep it safe.
  - Everyone else attacks.

The rotation staggers the warriors' arrivals, so the Cave is almost always occupied and the Dragon receives damage on most steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Staggered warrior rotation.

    - Village: feed villagers that have gone 2 steps without food, spawn
      warriors early (each one adds 3 damage per step), send fed warriors to
      the Cave, and keep farmers farming unless the Dragon is nearly dead.
    - Cave: attack until a villager has gone 4 steps without food, then return
      to the Village. Always keep at least one attacker in the Cave so the
      Dragon never regenerates on a step with no attack.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 4     # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1    # village: warrior may go to cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    FARMER_SPAWN_WHEAT = 10
    FINISH_DRAGON_HP = 15      # farmers join the attack only when the Dragon is this low
    FARMER_MIN_HP_FOR_CAVE = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        assigned = set()

        # 1) Eat: villagers close to starving must eat now.
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                wheat -= 1  # each meal consumes 1 wheat

        remaining = [c for c in components if id(c) not in assigned]

        # 2) Spawn a warrior early if affordable (two farmers, 12 wheat).
        free_farmers = [c for c in remaining if c.role == "Farmer"]
        if wheat >= self.WARRIOR_SPAWN_WHEAT and len(free_farmers) >= 2:
            for c in free_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))
            wheat -= self.WARRIOR_SPAWN_WHEAT

        remaining = [c for c in components if id(c) not in assigned]

        # 3) Fed warriors go to the Cave to attack.
        for c in remaining:
            if c.role == "Warrior" and c.steps_since_meal <= self.WARRIOR_READY_STEPS:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

        remaining = [c for c in components if id(c) not in assigned]

        # 4) Farmers join the final attack only when the Dragon is nearly dead.
        for c in remaining:
            if (c.role == "Farmer"
                    and dragon_hp <= self.FINISH_DRAGON_HP
                    and c.hp >= self.FARMER_MIN_HP_FOR_CAVE
                    and c.steps_since_meal <= self.WARRIOR_READY_STEPS):
                environment.assign_group(c, "cave")
                assigned.add(id(c))

        # 5) Everyone else works the farm.
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        retreat = set()

        # Decide who must leave.
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                retreat.add(id(c))
            elif c.role == "Farmer" and c.hp <= 1:
                retreat.add(id(c))

        # Keep the Cave occupied so the Dragon cannot regenerate.
        stayers = [c for c in components if id(c) not in retreat]
        if not stayers and components:
            # Everyone would leave: keep the freshest one (lowest steps_since_meal).
            keep = min(components, key=lambda c: c.steps_since_meal)
            retreat.discard(id(keep))

        for c in components:
            if id(c) in retreat:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```