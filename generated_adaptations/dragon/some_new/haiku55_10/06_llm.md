## Diagnosis

The required-constraint failures ("the Dragon must be killed") mean the game was never won within 30 steps. The previous version was too slow in three ways:

1. **Only one warrior per step at most**, and even that was gated behind a conservative reserve.
2. **Too few warriors attacked.** Farmers, which deal 1 damage, were kept on the farm while wheat was available for spawning.
3. **The spawn rule was misread.** The spec says every two villagers in the "spawn warrior" group plus 12 wheat produce one warrior, so a larger spawn group yields several warriors in one step. Pairs are not consumed, so farmers can be reused as spawners.

The optional-test hint also indicated that wheat was sitting unused while farmers farmed, so the reserve was too strict.

## Revised strategy

**Principle:** Build a warrior army early and keep it attacking continuously. Continuous attacks prevent the Dragon from regenerating, and 100 HP at 3 damage per warrior requires roughly 6 to 8 warriors attacking together.

**Village:**
1. **Eat first:** Villagers with `steps_since_meal >= 2` eat, as long as wheat remains.
2. **Reserve only what is needed:** Keep a reserve of one wheat for each villager (anywhere in the game) who has not eaten since the last step. This is the true next-step meal demand, so the reserve is no longer overly conservative.
3. **Mass spawning:** Fed farmers form spawn-warrior groups in even numbers. The number of warriors spawned is limited by `(wheat - eat cost - reserve) // 12`, and by the number of pairs available. Spawning continues until about step 26, since later warriors cannot reach the Dragon in time.
4. **Attack force:** Fed warriors go to the cave.
5. **Economy:** Remaining farmers work the farm to fund the next spawns.

**Cave:**
- Villagers with `steps_since_meal >= 3` return to the village to eat.
- Everyone else attacks every step, so the Dragon never regenerates.

**Integrity:** Each component gets exactly one decision, stored by index. Any component without an explicit decision defaults to "farm" in the village and "attack" in the cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Mass-spawn warrior rush with continuous pressure.

    Key facts used:
      - The Dragon only regenerates on steps where nobody attacks, so keeping
        attackers in the cave every step prevents regeneration.
      - Warriors deal 3 damage vs 1 for farmers, and each pair of villagers in
        the "spawn warrior" group can produce one warrior per step (pairs are
        not consumed), so spawning is limited mainly by wheat.
      - Starving villagers deal no damage and die after 6 steps without a meal.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 3     # return to village from cave at this many steps
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1
    LAST_SPAWN_STEP = 26          # later warriors cannot reach the dragon in time

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decisions = {}
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        # Global meal demand: everyone who has not eaten since the last step
        # will need food soon, so reserve one wheat for each of them.
        all_villagers = list(environment.warriors) + list(environment.farmers)
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 1)

        # 1. Feed hungry villagers, most-hungry first, within the wheat budget.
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

        # 2. Mass spawning: fed farmers in even-sized spawn groups.
        fed_farmers = [i for i in range(n)
                       if i not in decisions
                       and components[i].role == "Farmer"
                       and components[i].steps_since_meal < self.EAT_THRESHOLD_VILLAGE]

        if dragon_alive and step <= self.LAST_SPAWN_STEP:
            spendable = wheat - reserve
            affordable = max(0, spendable) // self.WARRIOR_SPAWN_COST
            pairs = min(len(fed_farmers) // 2, affordable)
            spawn_count = 2 * pairs
            for i in fed_farmers[:spawn_count]:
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
                # Return to eat before starving; starving villagers deal no damage.
                environment.assign_group(c, "village")
            else:
                # Keep attacking every step so the Dragon never regenerates.
                environment.assign_group(c, "attack")
```