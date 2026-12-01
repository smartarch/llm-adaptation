from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Early-strike, continuous-spawn strategy with strict wheat accounting.
    - Village: feed by urgency limited by wheat; reserve wheat for next step's
      meals; spawn warriors from idle pairs (farmers first) while affordable;
      keep farmers on the farm only when wheat is short; send the rest to attack.
    - Cave: attack while fed; return to the village at 3 steps without food.
    """

    EAT_AT = 2                 # eat in the village at this many steps without food
    RESERVE_AT = 1             # villagers at this count will be due next step
    RECALL_AT = 3              # leave the cave at this many steps without food
    WARRIOR_COST = 12
    STRIKE_STEP = 8            # start striking at this step at the latest
    STRIKE_WARRIORS = 4        # or once this many warriors exist
    SPAWN_CUTOFF_STEP = 24     # later warriors cannot pay back in time

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _strike_mode(self, environment, step):
        if environment.dragon.hp < 100:
            return True
        if step >= self.STRIKE_STEP:
            return True
        return len(environment.warriors) >= self.STRIKE_WARRIORS

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        budget = environment.farm.wheat
        strike = self._strike_mode(environment, step)

        group_of = {}

        # 1. Meals: most urgent first, limited by the wheat actually available.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1:
                group_of[id(c)] = "eat"
                budget -= 1

        idle = [c for c in components if id(c) not in group_of]

        # 2. Reserve wheat for villagers who will be due for a meal soon.
        reserve = 0
        for c in list(environment.warriors) + list(environment.farmers):
            if c.location == "Village" and id(c) in group_of:
                continue
            if c.steps_since_meal >= self.RESERVE_AT:
                reserve += 1

        # 3. Spawn warriors from idle pairs (farmers first) while wheat allows.
        can_spawn = dragon_alive and step < self.SPAWN_CUTOFF_STEP
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        while can_spawn and len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
            a, b = idle[0], idle[1]
            group_of[id(a)] = "spawn warrior"
            group_of[id(b)] = "spawn warrior"
            idle = idle[2:]
            budget -= self.WARRIOR_COST

        # 4. Everyone else: farm only when wheat is short, otherwise attack.
        farmers = [c for c in idle if c.role == "Farmer"]
        warriors = [c for c in idle if c.role != "Farmer"]

        if not dragon_alive or not strike:
            # Build phase: idle villagers work the farm to fund warriors.
            for c in idle:
                group_of[id(c)] = "farm"
        else:
            # Strike phase: keep farmers working only while wheat is short.
            wheat_short = budget < reserve + self.WARRIOR_COST
            keep = len(farmers) if wheat_short else 0
            for c in farmers[:keep]:
                group_of[id(c)] = "farm"
            for c in farmers[keep:] + warriors:
                group_of[id(c)] = "cave"

        # 5. Assign every component exactly once; default to farming.
        for c in components:
            environment.assign_group(c, group_of.get(id(c), "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RECALL_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")