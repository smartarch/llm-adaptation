## Diagnosis

The remaining failures are reserve bugs in the village step:

1. **Under-reserved spawning.** The reserve counted villagers who had eaten a step ago but ignored the cave villagers who will return hungry, and the emergency spawn ignored the reserve entirely. Wheat dropped to 0 while someone still needed a meal next step.
2. **Over-reserved margin.** The fixed margin of 2 blocked spawns that were actually safe, which slowed the army.

## Revised strategy

Wheat is only added by farming, so the wheat left after this step's spawns is a lower bound on what is available next step. That makes an exact check safe:

- **Required next-step wheat** = (all villagers with `steps_since_meal >= 1`) minus (villagers eating this step). Every such villager will need a meal within the next two steps.
- **Spawns must leave at least that much wheat.** The margin is removed. Spawning uses `wheat - required` as spendable wheat.
- **Emergency warrior** (no warriors left) uses the same exact check, so it still fires as soon as it is affordable without starving anyone.

Feeding, the economy and army phases, cave rotation, and the one-assignment-per-component integrity check are unchanged.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-army strategy with an exact next-step food reserve.

    Key facts used:
      - Farmers yield 5 wheat per step, so a 10-wheat farmer pays back quickly.
      - Warriors deal 3 damage per step; the Dragon regenerates only on steps
        where nobody attacks, so the cave should not be left empty.
      - Villagers starve after 6 steps without a meal and deal no damage while
        starving, so cave villagers return to eat at 4 steps.
      - Wheat only increases during a step (farming), so the wheat left after
        this step's spending is a safe lower bound for next step's meals.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in the village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 4     # leave the cave for food at this many steps
    FARMER_SPAWN_COST = 10
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1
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

        all_villagers = list(environment.warriors) + list(environment.farmers)
        needing_food = sum(1 for v in all_villagers if v.steps_since_meal >= 1)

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

        # Villagers who ate this step no longer need food next step.
        # Everyone else with steps_since_meal >= 1 will need a meal soon.
        eaten_now = sum(1 for i in decisions if decisions[i] == "eat")
        required_next = max(0, needing_food - eaten_now)

        # Fed farmers are candidates for spawning (pairs are not consumed).
        fed_farmers = [i for i in range(n)
                       if i not in decisions
                       and components[i].role == "Farmer"
                       and components[i].steps_since_meal < self.EAT_THRESHOLD_VILLAGE]

        no_warriors = len(environment.warriors) == 0
        current_farmers = len(environment.farmers)

        # 2a. Emergency: with no warriors, nobody can damage the dragon.
        #     Spawn a warrior as soon as wheat covers it and the reserve.
        if dragon_alive and no_warriors and len(fed_farmers) >= 2:
            if wheat - required_next >= self.WARRIOR_SPAWN_COST:
                for i in fed_farmers[:2]:
                    decisions[i] = "spawn warrior"
                wheat -= self.WARRIOR_SPAWN_COST
                fed_farmers = [i for i in fed_farmers if i not in decisions]

        # 2b. Economy phase: grow the farmer base early.
        if (dragon_alive and step <= self.FARMER_PHASE_END
                and current_farmers < self.FARMER_TARGET):
            spendable = wheat - required_next
            affordable = max(0, spendable) // self.FARMER_SPAWN_COST
            pairs = min(len(fed_farmers) // 2, affordable)
            for i in fed_farmers[:2 * pairs]:
                decisions[i] = "spawn farmer"
            wheat -= pairs * self.FARMER_SPAWN_COST
            fed_farmers = [i for i in fed_farmers if i not in decisions]

        # 2c. Army phase: convert spare wheat into warriors.
        if dragon_alive and step <= self.WARRIOR_LAST_SPAWN:
            spendable = wheat - required_next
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