## Diagnosis

The test failures came from three problems in the previous code:

1. **Eating without wheat:** Eat assignments were made without checking the remaining wheat, so the game rejected them.
2. **Unassigned components:** The village logic built several overlapping lists and used `id()`-based sets, which made it easy to skip a component. The game then reported it as unassigned.
3. **Starvation:** The code spawned warriors without reserving wheat for the meals that were due next step, so villagers starved.

## Revised strategy

**Principle:** Damage the Dragon continuously. The Dragon only regenerates on steps when nobody attacks, so keeping at least one attacker in the cave every step prevents regeneration. Warriors deal 3 damage, so the army should grow early.

**Village:**
1. **Eat with a budget:** Villagers with `steps_since_meal >= 2` eat, most-hungry first, and each meal is only assigned while wheat remains. Anyone who cannot be fed still gets a group.
2. **Spawn with a reserve:** One warrior is spawned per step from two fed farmers, but only if wheat covers the 12-wheat cost plus one meal for every villager who will be hungry soon. This prevents the starvation the tests flagged. Spawning stops late in the game because a warrior spawned near step 30 cannot contribute.
3. **Attack force:** Fed warriors go to the cave.
4. **Economy:** Everyone else farms, so wheat keeps coming in.

**Cave:**
- Villagers with `steps_since_meal >= 3` return to the village to eat, which keeps every villager's meal gap under 6 steps.
- Everyone else attacks, so the Dragon never gets a step to regenerate.

**Assignment integrity:** Each component receives exactly one decision, stored by index in a single dictionary. A default of "farm" (village) or "attack" (cave) covers any component without an explicit decision.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Continuous-pressure warrior rush with food discipline.

    Key facts used:
      - The Dragon only regenerates on steps where nobody attacks, so keeping
        at least one attacker in the cave every step prevents regeneration.
      - Warriors deal 3 damage vs 1 for farmers, so spawning warriors early
        accelerates the kill.
      - Starving villagers deal no damage and die after 6 steps without a meal.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 3     # go back to village from cave at this many steps
    WARRIOR_SPAWN_COST = 12
    LAST_SPAWN_STEP = 24          # late warriors cannot contribute before step 30

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decisions = {}
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        # 1. Feed hungry villagers, most-hungry first, within the wheat budget.
        hungry = sorted(
            (i for i in range(n)
             if components[i].steps_since_meal >= self.EAT_THRESHOLD_VILLAGE),
            key=lambda i: -components[i].steps_since_meal,
        )
        for i in hungry:
            if wheat >= 1:
                decisions[i] = "eat"
                wheat -= 1
            else:
                # Cannot afford a meal this step; keep farming for wheat.
                decisions[i] = "farm"

        free = [i for i in range(n) if i not in decisions]

        # 2. Spawn one warrior from two fed farmers, if wheat allows and the
        #    warrior can still matter. Reserve wheat for villagers who will be
        #    hungry soon (steps_since_meal >= 1).
        fed_farmers = [i for i in free
                       if components[i].role == "Farmer"
                       and components[i].steps_since_meal < self.EAT_THRESHOLD_VILLAGE]
        soon_hungry = sum(1 for c in components if c.steps_since_meal >= 1)
        if (dragon_alive and step <= self.LAST_SPAWN_STEP
                and len(fed_farmers) >= 2
                and wheat >= self.WARRIOR_SPAWN_COST + soon_hungry):
            for i in fed_farmers[:2]:
                decisions[i] = "spawn warrior"
            wheat -= self.WARRIOR_SPAWN_COST
            free = [i for i in free if i not in decisions]

        # 3. Fed warriors go to the cave to attack; everyone else farms.
        for i in free:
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