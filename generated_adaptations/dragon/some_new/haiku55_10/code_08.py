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