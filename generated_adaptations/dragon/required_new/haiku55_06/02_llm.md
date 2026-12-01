## Strategy: Attack-Every-Step With Food Rotation

**Core idea:** The Dragon regenerates 5 HP per step once it has been hit, so damage has to be sustained. Every step, as many villagers as possible should be in the Cave attacking. Warriors are the best attackers (3 damage vs. 1), so spare wheat goes into warrior spawns.

**Food rotation:** Villagers in the Cave cannot eat, and a villager starves after 6 steps without a meal. Cave villagers are therefore recalled to the Village once `steps_since_meal` reaches 3, which leaves a margin for the one-step trip. In the Village, anyone with `steps_since_meal >= 2` is sent to the "eat" group.

**Village assignments (`assign_in_village`):**
1. Villagers who are due for food go to "eat" (consumes wheat, so the count is limited by the wheat available).
2. If there is enough wheat left for a warrior (12) and at least two idle villagers, two of them go to "spawn warrior" while the Dragon is still alive. Spawning stops late in the game, when there is little time left to benefit from new units.
3. Remaining healthy villagers go to "cave" to attack. If wheat is too low to keep eating, some villagers stay on "farm" to rebuild the food supply.

**Cave assignments (`assign_in_cave`):**
1. Villagers with `steps_since_meal >= 3` go to "village" to eat, so they never starve, and they are not attacking while starving.
2. Everyone else goes to "attack". Warriors and farmers both contribute damage, and the Dragon takes damage every step.

This keeps damage flowing every step, which minimises the Dragon's regeneration, while the eating rule ensures no villager starves.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Attack-every-step strategy with food rotation.
    - Cave: attack every step; recall villagers to the Village when they are
      about to starve (steps_since_meal >= 3) so they always eat in time.
    - Village: feed villagers that are due for a meal, spawn warriors when
      wheat allows, and send the remaining healthy villagers to the Cave.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat when this many steps without food
    RECALL_THRESHOLD_CAVE = 3   # leave the cave when this many steps without food
    WARRIOR_COST = 12
    SPAWN_CUTOFF_STEP = 22      # no new spawns this late in the 30-step game
    MIN_WHEAT_RESERVE = 2       # keep some wheat for feeding

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat

        eat, spawn, cave, farm = [], [], [], []

        # 1. Feed villagers that are due for a meal (eating consumes 1 wheat).
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE]
        fed_budget = wheat
        for c in hungry:
            if fed_budget >= 1:
                eat.append(c)
                fed_budget -= 1
            else:
                farm.append(c)  # cannot eat, nothing else to do

        remaining = [c for c in components if c not in hungry]

        # 2. Spawn warriors (two villagers + 12 wheat each) while the fight is still on.
        can_spawn = (
            dragon_alive
            and step < self.SPAWN_CUTOFF_STEP
            and fed_budget - self.MIN_WHEAT_RESERVE >= self.WARRIOR_COST
            and len(remaining) >= 2
        )
        if can_spawn:
            spawn = remaining[:2]
            remaining = remaining[2:]

        # 3. Healthy villagers attack; keep some on the farm if food is scarce.
        for c in remaining:
            if not dragon_alive:
                farm.append(c)
            elif fed_budget < self.MIN_WHEAT_RESERVE and c.role == "Farmer" and wheat < 3:
                farm.append(c)  # farmers help restore the wheat supply
            else:
                cave.append(c)

        for c in eat:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RECALL_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```