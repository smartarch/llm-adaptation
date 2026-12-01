## Diagnosis

The report shows that the game is still not won within 30 steps in some seeds, and the average win takes 24 steps. The strategy starts building warriors too late and keeps too many villagers farming late in the game.

1. **The economy was not compounded.** Farmers return 5 wheat per step, which pays back a 10-wheat farmer in two steps. The previous version spawned only warriors, so wheat stayed low and the army grew slowly.
2. **The reserve was too large.** Reserving one wheat for every villager blocked spawns even when meal needs were modest.
3. **Farmers never attacked.** Late in the game, farmers kept producing wheat that was no longer needed. Their 1 damage per step was wasted.

## Revised strategy

The plan has two phases.

**Phase 1, economy (early steps):** Spawn farmers from pairs of fed farmers until about six farmers exist. Each new farmer pays back its cost quickly and funds later warriors.

**Phase 2, army (mid steps):** Spawn warriors from fed farmers while wheat remains above a reserve. The reserve counts only villagers who have not eaten since the last step, which is the real near-term meal demand. Warriors spawned after about step 20 cannot deal enough damage to matter, so spawning stops there.

**Attack:** Fed warriors go to the cave every step. Late in the game, fed farmers also attack, since their wheat is no longer needed.

**Food rotation:** Villagers in the cave return to the village at `steps_since_meal >= 4`, eat, and go back. This keeps every villager below the 6-step starvation limit, and the army naturally rotates so that most warriors are attacking at any time.

**Integrity:** Each component is assigned exactly once through an index-to-decision map with a safe default.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-then-army strategy with continuous warrior pressure.

    Key facts used:
      - Farmers yield 5 wheat per step, so a 10-wheat farmer pays back in ~2 steps.
      - Warriors deal 3 damage per step; the Dragon regenerates only on steps
        where nobody attacks, so the cave should never be empty.
      - Villagers starve after 6 steps without a meal and deal no damage while
        starving, so anyone in the cave returns to eat at 4 steps.
    """

    EAT_THRESHOLD_VILLAGE = 2     # eat in the village when steps_since_meal >= this
    RETURN_THRESHOLD_CAVE = 4     # leave the cave for food at this many steps
    FARMER_SPAWN_COST = 10
    WARRIOR_SPAWN_COST = 12
    EAT_COST = 1
    FARMER_TARGET = 6             # build economy up to this many farmers
    FARMER_PHASE_END = 6          # only spawn farmers in early steps
    WARRIOR_LAST_SPAWN = 20       # later warriors cannot contribute in time
    FARMER_ATTACK_START = 16      # late game: farmers join the attack

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        n = len(components)
        decisions = {}
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        # Near-term meal demand: villagers that have not eaten since the last step.
        all_villagers = list(environment.warriors) + list(environment.farmers)
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 1)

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

        current_farmers = len(environment.farmers)

        # 2a. Economy phase: grow the farmer base early.
        if (dragon_alive and step <= self.FARMER_PHASE_END
                and current_farmers < self.FARMER_TARGET):
            spendable = wheat - reserve
            affordable = max(0, spendable) // self.FARMER_SPAWN_COST
            pairs = min(len(fed_farmers) // 2, affordable)
            for i in fed_farmers[:2 * pairs]:
                decisions[i] = "spawn farmer"
            wheat -= pairs * self.FARMER_SPAWN_COST
            fed_farmers = [i for i in fed_farmers if i not in decisions]

        # 2b. Army phase: convert spare wheat into warriors.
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