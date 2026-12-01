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