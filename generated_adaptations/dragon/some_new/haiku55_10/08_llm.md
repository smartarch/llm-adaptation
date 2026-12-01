## Diagnosis

The game is still not won within 30 steps, so the Dragon is not dying fast enough. There are three causes:

1. **Warriors spend too much time idle.** A warrior returned from the cave at `steps_since_meal >= 3`, and the village reserve was large, so warriors often sat out or stayed in the village for several steps.
2. **The reserve was too conservative.** Counting every villager as needing food kept spawning too low, which starved the army growth needed for a 100 HP kill.
3. **Warriors could stay in the cave longer.** A warrior only deals damage while `steps_since_meal < 6`, so with a threshold of 4 the attack window is still safe and the cycle can be tighter.

## Revised strategy

**Principle:** Maximize sustained warrior damage. Each warrior can attack for up to four steps after a meal, then returns for food.

**Village:**
1. **Eat first:** Villagers with `steps_since_meal >= 2` eat, most hungry first, while wheat remains.
2. **Send fed warriors to attack:** Any warrior that ate recently or is fully fed goes to the cave immediately, so the army attacks continuously.
3. **Spawn warriors:** Fed farmers form pairs in the "spawn warrior" group. The number spawned is limited by spendable wheat (wheat minus a reserve of one meal per villager), and spawning stops at step 24, since later warriors cannot contribute.
4. **Farm:** Everyone else works the farm.

**Cave:**
- Warriors with `steps_since_meal >= 4` go home to eat, before they reach the 6-step starvation limit.
- Everyone else attacks every step, so the Dragon never gets a free regeneration step.

**Integrity:** Each component is assigned exactly once, using an index-to-decision map with a safe default.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Continuous warrior pressure with food rotation.

    Key facts used:
      - The Dragon regenerates only on steps where nobody attacks, so keeping
        attackers in the cave prevents regeneration.
      - Warriors deal 3 damage vs 1 for farmers. Pairs in the "spawn warrior"
        group produce one warrior per 12 wheat each step; pairs are not consumed.
      - Villagers starve after 6 steps without eating and deal no damage while
        starving, so they must rotate home before that.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in the village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 4     # leave the cave for food at this many steps
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1
    LAST_SPAWN_STEP = 24          # later warriors cannot reach the dragon in time

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decisions = {}
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        # Reserve one meal for every villager so spawning never starves the army.
        total_villagers = len(environment.warriors) + len(environment.farmers)

        # 1. Feed hungry villagers, most hungry first, within the wheat budget.
        hungry = sorted(
            (i for i in range(n)
             if components[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE),
            key=lambda i: -components[i].steps_since_meal,
        )
        for i in hungry:
            if wheat >= self.EAT_COST:
                decisions[i] = "eat"
                wheat -= self.EAT_COST
            else:
                decisions[i] = "farm"

        # 2. Spawn warriors from fed farmers in pairs, using only spendable wheat.
        fed_farmers = [i for i in range(n)
                       if i not in decisions
                       and components[i].role == "Farmer"
                       and components[i].steps_since_meal < self.EAT_THRESHOLD_VILLAGE]

        if dragon_alive and step <= self.LAST_SPAWN_STEP:
            spendable = wheat - total_villagers
            affordable = max(0, spendable) // self.WARRIOR_SPAWN_COST
            pairs = min(len(fed_farmers) // 2, affordable)
            for i in fed_farmers[:2 * pairs]:
                decisions[i] = "spawn warrior"
            wheat -= pairs * self.WARRIOR_SPAWN_COST

        # 3. Fed warriors attack from the cave; everyone else works the farm.
        for i in range(n):
            if i in decisions:
                continue
            c = components[i]
            if (dragon_alive and c.role == "Warrior"
                    and c.steps_since_meal < self.EAT_THRESHOLD_VILLAGE):
                decisions[i] = "cave"
            else:
                decisions[i] = "farm"

        # Exactly one assignment per component.
        for i in range(n):
            environment.assign_group(components[i], decisions.get(i, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                # Go home to eat before starvation removes damage output.
                environment.assign_group(c, "village")
            else:
                # Keep attacking so the Dragon never regenerates.
                environment.assign_group(c, "attack")
```