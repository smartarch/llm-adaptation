from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warrior rotation strategy:
      - Warriors that were fed recently attack the Dragon in the Cave.
      - Every villager eats before reaching the starvation limit (6 steps).
      - Farmers stay in the Village to produce wheat, eat and fund spawns.
      - Extra warriors are spawned when wheat allows.
    """

    EAT_THRESHOLD_VILLAGE = 2   # eat in village when steps_since_meal >= this
    CAVE_ENTRY_MAX_STEPS = 1    # only enter cave if fed within this many steps
    CAVE_STAY_MAX_STEPS = 3     # keep attacking while steps_since_meal <= this
    MIN_HP_FOR_CAVE = 3
    WHEAT_RESERVE = 2           # extra wheat kept beyond spawn cost

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _steps(c):
        return getattr(c, "steps_since_meal", 0) or 0

    @staticmethod
    def _hp(c):
        return getattr(c, "hp", 0) or 0

    @staticmethod
    def _role(c):
        return getattr(c, "role", "")

    def _dragon_alive(self, environment):
        dragon = getattr(environment, "dragon", None)
        if dragon is None:
            return True
        return (getattr(dragon, "hp", 1) or 0) > 0

    def _wheat(self, environment):
        farm = getattr(environment, "farm", None)
        if farm is None:
            return 0
        return getattr(farm, "wheat", 0) or 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = self._dragon_alive(environment)
        wheat = self._wheat(environment)

        must_eat = []
        ready = []      # fed recently, not needing a meal
        for c in components:
            if self._steps(c) >= self.EAT_THRESHOLD_VILLAGE:
                must_eat.append(c)
            else:
                ready.append(c)

        # Decide which ready villagers go to the cave (warriors only).
        cave_team = []
        if dragon_alive:
            for c in ready:
                if (self._role(c) == "Warrior"
                        and self._steps(c) <= self.CAVE_ENTRY_MAX_STEPS
                        and self._hp(c) >= self.MIN_HP_FOR_CAVE):
                    cave_team.append(c)

        remaining = [c for c in ready if c not in cave_team]

        # Spawn a warrior if affordable and two idle farmers are available.
        spawn_team = []
        if wheat >= 12 + self.WHEAT_RESERVE:
            idle_farmers = [c for c in remaining if self._role(c) == "Farmer"]
            if len(idle_farmers) >= 2:
                spawn_team = idle_farmers[:2]

        spawn_ids = {id(c) for c in spawn_team}
        farm_team = [c for c in remaining if id(c) not in spawn_ids]

        for c in must_eat:
            environment.assign_group(c, "eat")
        for c in cave_team:
            environment.assign_group(c, "cave")
        for c in spawn_team:
            environment.assign_group(c, "spawn warrior")
        for c in farm_team:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) <= self.CAVE_STAY_MAX_STEPS and self._hp(c) > 0:
                environment.assign_group(c, "attack")
            else:
                # Too hungry to fight safely: return to eat.
                environment.assign_group(c, "village")