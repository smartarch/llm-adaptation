from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False
        self.max_population = 8

    # ---------- helpers ----------

    def _check_attack_started(self, environment):
        if environment.dragon.hp < 100:
            self.attack_started = True
        elif len(environment.warriors) >= 2:
            self.attack_started = True

    def _num_villagers(self, environment):
        return len(environment.warriors) + len(environment.farmers)

    def _reserve(self, components, environment):
        """Wheat needed for meals that will come due within ~2 steps."""
        total = self._num_villagers(environment)
        soon_due = sum(1 for c in components if c.steps_since_meal >= 3)
        soon_due += sum(1 for c in environment.warriors
                        if c.location == "Cave" and c.steps_since_meal >= 3)
        soon_due += sum(1 for c in environment.farmers
                        if c.location == "Cave" and c.steps_since_meal >= 3)
        return soon_due + (total - soon_due)  # baseline: one meal per villager

    # ---------- village ----------

    def assign_in_village(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}
        wheat = environment.farm.wheat

        # 1) eating has absolute priority (buffer of 2 before starvation),
        #    but only if there is actually wheat for the meal
        meals_due = [c for c in components if c.steps_since_meal >= 4]
        meals_affordable = min(len(meals_due), wheat)
        eaten = 0
        for c in meals_due:
            if eaten < meals_affordable:
                assignments[c] = "eat"
                eaten += 1

        remaining = [c for c in components if c not in assignments]
        wheat_left = wheat - eaten

        # 2) spawning only during buildup, with a strict meal reserve
        total = self._num_villagers(environment)
        if total < self.max_population and len(remaining) >= 2:
            reserve = self._reserve(components, environment)
            no_warriors = len(environment.warriors) == 0
            spawn = None
            if total < 5:
                if no_warriors and wheat_left >= 12 + reserve:
                    spawn = "spawn warrior"
                elif wheat_left >= 10 + reserve:
                    spawn = "spawn farmer"
            else:
                if wheat_left >= 12 + reserve:
                    spawn = "spawn warrior"
                elif wheat_left >= 10 + reserve:
                    spawn = "spawn farmer"
            if spawn:
                assignments[remaining[0]] = spawn
                assignments[remaining[1]] = spawn
                remaining = remaining[2:]

        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        # endgame rush: if a couple of steps of full-team damage finish the
        # dragon, everyone attacks - the game ends before starvation matters
        endgame = self.attack_started and environment.dragon.hp <= 12

        if self.attack_started:
            if endgame:
                # all fed villagers rush the dragon
                for c in warriors + farmers:
                    if c.steps_since_meal <= 2:
                        assignments[c] = "cave"
                    else:
                        assignments[c] = "farm"
            else:
                # well-fed warriors head to the cave; the rest farm
                for c in warriors:
                    if c.steps_since_meal <= 2:
                        assignments[c] = "cave"
                    else:
                        assignments[c] = "farm"
                # farmers farm; support the attack only if warrior damage is too low
                need_support = len(environment.warriors) < 2
                for c in farmers:
                    if need_support and c.steps_since_meal <= 2:
                        assignments[c] = "cave"
                    else:
                        assignments[c] = "farm"
        else:
            for c in remaining:
                assignments[c] = "farm"

        for c, g in assignments.items():
            environment.assign_group(c, g)

    # ---------- cave ----------

    def assign_in_cave(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}

        if not self.attack_started:
            for c in components:
                assignments[c] = "village"
        else:
            # leave at ssm >= 4 so the villager can still eat in time
            # (during the endgame rush, stay and finish the dragon - the
            # game ends before starvation kicks in)
            endgame = environment.dragon.hp <= 12
            for c in components:
                if c.steps_since_meal >= 4 and not endgame:
                    assignments[c] = "village"
                else:
                    assignments[c] = "attack"

        for c, g in assignments.items():
            environment.assign_group(c, g)