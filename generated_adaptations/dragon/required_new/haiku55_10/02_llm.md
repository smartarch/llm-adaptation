## Strategy: Fed Warrior Assault with Farmer Economy

**Core idea:** Warriors do most of the damage (3 vs. 1), so they are the main attackers. Farmers stay in the Village to produce the wheat needed for meals and for spawning more warriors.

**Village rules (`assign_in_village`):**
1. **Eat first:** any villager with `steps_since_meal >= 2` goes to `"eat"`. This keeps everyone well inside the 6-step starvation limit, including the travel time back from the Cave.
2. **Spawn warriors:** if wheat is at least 14 and at least 3 farmers are free, two farmers go to `"spawn warrior"`. This keeps a 2-wheat reserve above the 12-wheat cost. Spawning is a good investment because each warrior adds 3 damage per step.
3. **Send warriors to the Cave:** a warrior that has eaten recently (`steps_since_meal <= 1`) and is not eating this step goes to `"cave"`.
4. **Everyone else farms:** remaining farmers and warriors go to `"farm"`.

**Cave rules (`assign_in_cave`):**
1. **Retreat before starvation:** any villager with `steps_since_meal >= 3` returns to `"village"`. The one-step move plus the meal keeps them under 6 steps without food.
2. **Retreat weak farmers:** farmers with `hp <= 1` go back to the Village, since the Dragon's 40% area hit could kill them.
3. **Attack:** all other villagers in the Cave go to `"attack"`. Attacking every step also prevents the Dragon's regeneration.

Every component is assigned in each call, since assignments do not persist automatically. The strategy is written as a class derived from `DragonHuntAdaptation`.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors do the damage in the Cave; farmers keep the economy running
    (wheat for meals and for spawning new warriors). Villagers eat whenever
    they have gone 2 steps without food in the Village, and retreat from the
    Cave at 3 steps without food so they never reach the 6-step starvation limit.
    """

    EAT_THRESHOLD = 2          # village: eat when steps_since_meal >= this
    CAVE_RETREAT_STEPS = 3     # cave: go home when steps_since_meal >= this
    WARRIOR_READY_STEPS = 1    # village: warrior may leave for cave if steps_since_meal <= this
    WARRIOR_SPAWN_WHEAT = 12
    SPAWN_RESERVE = 2          # keep a small wheat buffer for meals
    MIN_FREE_FARMERS_FOR_SPAWN = 3

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = set()

        # 1) Eat: villagers close to starving must eat now.
        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        remaining = [c for c in components if id(c) not in assigned]

        # 2) Spawn a new warrior if affordable and enough farmers are free.
        free_farmers = [c for c in remaining if c.role == "Farmer"]
        can_spawn = (wheat >= self.WARRIOR_SPAWN_WHEAT + self.SPAWN_RESERVE
                     and len(free_farmers) >= self.MIN_FREE_FARMERS_FOR_SPAWN)
        if can_spawn:
            for c in free_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))

        remaining = [c for c in components if id(c) not in assigned]

        # 3) Fed warriors go to the Cave to attack.
        for c in remaining:
            if c.role == "Warrior" and c.steps_since_meal <= self.WARRIOR_READY_STEPS:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

        # 4) Everyone else works the farm.
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Retreat before starvation sets in.
            if c.steps_since_meal >= self.CAVE_RETREAT_STEPS:
                environment.assign_group(c, "village")
                continue
            # Retreat fragile farmers to avoid being killed by the Dragon's counterattack.
            if c.role == "Farmer" and c.hp <= 1:
                environment.assign_group(c, "village")
                continue
            # Otherwise keep attacking.
            environment.assign_group(c, "attack")
```