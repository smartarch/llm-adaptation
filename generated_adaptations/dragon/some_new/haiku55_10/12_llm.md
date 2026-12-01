## Diagnosis

Two required and optional failures remain:

1. **Starvation at step 23.** Wheat dropped to 0 after spawning, so three villagers who needed food the next step could not be fed. The reserve was computed before this step's meals were fully accounted for, and it had no safety margin for farm income that might not arrive.
2. **No warriors for several steps.** With no warriors, nobody could attack, and the economy phase consumed the wheat that a warrior spawn needed.

## Revised strategy

**Village:**
1. **Feed first.** Villagers with `steps_since_meal >= 2` eat, most hungry first, while wheat lasts.
2. **Reserve for next step.** Keep one wheat for every villager with `steps_since_meal >= 1`, plus a margin of 2. This covers the meals due next step even if farm income is delayed.
3. **Emergency warrior.** If no warriors exist, spawn a warrior from a fed farmer pair as soon as wheat covers the cost plus the forced meals this step. This runs before the economy phase.
4. **Economy phase (early).** Spawn farmers while wheat exceeds the reserve.
5. **Army phase.** Spawn warriors from fed farmer pairs while spendable wheat allows, until step 20.
6. **Attack.** Fed warriors attack. From step 16, fed farmers join the attack.

**Cave:** Villagers with `steps_since_meal >= 4` return to the village to eat. Everyone else attacks, so the Dragon never gets a free regeneration step.

**Integrity:** Each component gets exactly one decision through an index-to-group map with a safe default.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-army strategy with a next-step food reserve.

    Key facts used:
      - Farmers yield 5 wheat per step, so a 10-wheat farmer pays back quickly.
      - Warriors deal 3 damage per step; the Dragon regenerates only on steps
        where nobody attacks, so the cave should not be left empty.
      - Villagers starve after 6 steps without a meal and deal no damage while
        starving, so cave villagers return to eat at 4 steps.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in the village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 4     # leave the cave for food at this many steps
    FARMER_SPAWN_COST = 10
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1
    RESERVE_MARGIN = 2            # extra wheat kept as a safety buffer
    FARMER_TARGET = 6             # economy target
    FARMER_PHASE_END = 6          # only spawn farmers in early steps
    WARRIOR_LAST_SPAWN = 20       # later warriors cannot contribute in time
    FARMER_ATTACK_START = 16      # late game: fed farmers join the attack

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decisions = {}
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        # Next-step food demand: everyone who has eaten at least one step ago,
        # plus a safety margin in case farm income is delayed.
        all_villagers = list(environment.warriors) + list(environment.farmers)
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 1)
        reserve += self.RESERVE_MARGIN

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

        # Fed farmers are candidates for spawning (pairs are not consumed).
        fed_farmers = [i for i in range(n)
                       if i not in decisions
                       and components[i].role == "Farmer"
                       and components[i].steps_since_meal < self.EAT_THRESHOLD_VILLAGE]

        no_warriors = len(environment.warriors) == 0
        current_farmers = len(environment.farmers)

        # 2a. Emergency: with no warriors, nobody can damage the dragon.
        #     Spawn a warrior as soon as wheat covers it (reserve ignored).
        if dragon_alive and no_warriors and len(fed_farmers) >= 2:
            if wheat >= self.WARRIOR_SPAWN_COST:
                for i in fed_farmers[:2]:
                    decisions[i] = "spawn warrior"
                wheat -= self.WARRIOR_SPAWN_COST
                fed_farmers = [i for i in fed_farmers if i not in decisions]

        # 2b. Economy phase: grow the farmer base early.
        if (dragon_alive and step <= self.FARMER_PHASE_END
                and current_farmers < self.FARMER_TARGET):
            spendable = wheat - reserve
            affordable = max(0, spendable) // self.FARMER_SPAWN_COST
            pairs = min(len(fed_farmers) // 2, affordable)
            for i in fed_farmers[:2 * pairs]:
                decisions[i] = "spawn farmer"
            wheat -= pairs * self.FARMER_SPAWN_COST
            fed_farmers = [i for i in fed_farmers if i not in decisions]

        # 2c. Army phase: convert spare wheat into warriors.
        if dragon_alive and step <= self.WARRIOR_LAST_SPAWN:
            spendable = wheat - reserve
            affordable = max(0, spendable) // self.WARRIOR_SPAWN_COST
            pairs = min(len(fed_farmers) // 2, affordable)
            for i in fed_farmers[:2 * pairs]:
                decisions[i] = "spawn warrior"
            wheat -= pairs * self.WARRIOR_SPAWN_COST

        # 3. Everyone else: fed warriors attack; late-game fed farmers attack too;
        #    the rest work the farm.
        for i in range(n):
            if i in decisions:
                continue
            c = components[i]
            fed = c.steps_since_meal < self.EAT_THRESHOLD_VILLAGE
            if dragon_alive and fed and c.role == "Warrior":
                decisions[i] = "cave"
            elif dragon_alive and fed and step >= self.FARMER_ATTACK_START:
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