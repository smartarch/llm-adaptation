## Diagnosis

The remaining failures all show the same pattern: wheat falls to 0 or 1 while two to five villagers still need a meal the next step. There are two causes:

1. **Late-game farmers leave the farm.** From step 16, fed farmers joined the attack. That removes their 5-wheat-per-step income exactly when the army's meal demand is highest. The reserve can only protect meals from wheat that exists, so the income loss caused the shortfall.
2. **Zero margin.** The exact reserve is correct only if the wheat counted is real. Eating is limited by wheat, and unfed hungry villagers are pushed to "farm" without a guaranteed meal, so a one-wheat margin is needed to absorb rounding in the next step's demand.

## Revised strategy

- **Keep the farm running.** Farmers attack late only when spare wheat is comfortably above next-step demand. Otherwise they keep producing wheat.
- **Margin of one wheat** on all spawns, so the reserve never ends a step exactly at the limit.
- **Feeding, economy, army, emergency spawn, and cave rotation** are unchanged. Each component still gets exactly one decision.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-army strategy with a protected food reserve.

    Key facts used:
      - Farmers yield 5 wheat per step; warriors yield 2 but deal 3 damage.
      - The Dragon regenerates only on steps where nobody attacks, so the cave
        should not be left empty.
      - Villagers starve after 6 steps without a meal and deal no damage while
        starving, so cave villagers return to eat at 4 steps.
      - Farm income is the only source of wheat, so farmers should stay on the
        farm unless spare wheat is clearly sufficient.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in the village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 4     # leave the cave for food at this many steps
    FARMER_SPAWN_COST = 10
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1
    SPAWN_MARGIN = 1              # extra wheat kept above the next-step meal demand
    FARMER_TARGET = 6             # economy target
    FARMER_PHASE_END = 6          # only spawn farmers in early steps
    WARRIOR_LAST_SPAWN = 20       # later warriors cannot contribute in time
    FARMER_ATTACK_START = 16      # late game: farmers may join the attack
    FARMER_ATTACK_SURPLUS = 6     # farmers attack only with this much spare wheat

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

        # Villagers who ate this step do not need food next step.
        eaten_now = sum(1 for i in decisions if decisions[i] == "eat")
        required_next = max(0, needing_food - eaten_now) + self.SPAWN_MARGIN

        fed_farmers = [i for i in range(n)
                       if i not in decisions
                       and components[i].role == "Farmer"
                       and components[i].steps_since_meal < self.EAT_THRESHOLD_VILLAGE]

        no_warriors = len(environment.warriors) == 0
        current_farmers = len(environment.farmers)

        # 2a. Emergency: with no warriors, nobody can damage the dragon.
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

        # 3. Fed warriors attack. Fed farmers attack late only when wheat is
        #    clearly in surplus; otherwise they keep the farm producing.
        farmers_may_attack = (step >= self.FARMER_ATTACK_START
                              and wheat - required_next >= self.FARMER_ATTACK_SURPLUS)
        for i in range(n):
            if i in decisions:
                continue
            c = components[i]
            fed = c.steps_since_meal < self.EAT_THRESHOLD_VILLAGE
            if dragon_alive and fed and c.role == "Warrior":
                decisions[i] = "cave"
            elif dragon_alive and fed and farmers_may_attack:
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