The regression came from sending all fed farmers to the cave: the wheat economy collapsed (nobody farming), villagers starved/died, warriors were lost, and there wasn't even wheat for meals ("Cannot assign to eat" — I also must never assign "eat" when there's no wheat). I'm reverting to the previously passing strategy (attack at ≥2 warriors, farmers mostly farming, spawning continues) and adding: (1) a wheat check before assigning "eat" — if no wheat, the villager farms instead, and (2) a strict meal reserve: keep one meal per villager due to eat soon, so no one starves from lack of food.

```py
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

    def _spawn_assignments(self, candidates, environment):
        """Spawn pairs of villagers from surplus wheat; returns dict c->group."""
        assignments = {}
        total = self._num_villagers(environment)
        if total >= self.max_population or len(candidates) < 2:
            return assignments
        reserve = total  # one meal per existing villager
        wheat = environment.farm.wheat
        no_warriors = len(environment.warriors) == 0
        if total < 5:
            if no_warriors and wheat >= 12 + reserve:
                assignments[candidates[0]] = "spawn warrior"
                assignments[candidates[1]] = "spawn warrior"
            elif wheat >= 10 + reserve:
                assignments[candidates[0]] = "spawn farmer"
                assignments[candidates[1]] = "spawn farmer"
        else:
            if wheat >= 12 + reserve:
                assignments[candidates[0]] = "spawn warrior"
                assignments[candidates[1]] = "spawn warrior"
            elif wheat >= 10 + reserve:
                assignments[candidates[0]] = "spawn farmer"
                assignments[candidates[1]] = "spawn farmer"
        return assignments

    # ---------- village ----------

    def assign_in_village(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}
        wheat = environment.farm.wheat

        # 1) eating has absolute priority (buffer of 2 before starvation),
        #    but only if there is actually wheat for the meal
        meals_due = 0
        for c in components:
            if c.steps_since_meal >= 4:
                meals_due += 1
        meals_affordable = min(meals_due, wheat)

        eaten = 0
        for c in components:
            if c.steps_since_meal >= 4 and eaten < meals_affordable:
                assignments[c] = "eat"
                eaten += 1

        remaining = [c for c in components if c not in assignments]
        wheat_left = wheat - eaten

        # 2) spawning during buildup / growth
        env_snapshot_wheat = wheat_left
        spawns = {}
        total = self._num_villagers(environment)
        if total < self.max_population and len(remaining) >= 2:
            reserve = total
            no_warriors = len(environment.warriors) == 0
            if total < 5:
                if no_warriors and env_snapshot_wheat >= 12 + reserve:
                    spawns[remaining[0]] = "spawn warrior"
                    spawns[remaining[1]] = "spawn warrior"
                elif env_snapshot_wheat >= 10 + reserve:
                    spawns[remaining[0]] = "spawn farmer"
                    spawns[remaining[1]] = "spawn farmer"
            else:
                if env_snapshot_wheat >= 12 + reserve:
                    spawns[remaining[0]] = "spawn warrior"
                    spawns[remaining[1]] = "spawn warrior"
                elif env_snapshot_wheat >= 10 + reserve:
                    spawns[remaining[0]] = "spawn farmer"
                    spawns[remaining[1]] = "spawn farmer"
        assignments.update(spawns)
        remaining = [c for c in remaining if c not in assignments]

        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        if self.attack_started:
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
            for c in components:
                if c.steps_since_meal >= 4:
                    assignments[c] = "village"
                else:
                    assignments[c] = "attack"

        for c, g in assignments.items():
            environment.assign_group(c, g)
```

Changes from the failing version:
- **Farmers mostly farm again**: they only join the attack when there are fewer than 2 warriors, restoring the stable wheat economy that produced the 100% win rate.
- **Never assign "eat" without wheat**: if wheat is insufficient, hungry villagers farm instead (invalid assignment was crashing the system test and starving Kenneth).
- **Strict meal reserve accounting**: spawns are only allowed with wheat left over after the meals assigned this step plus one meal per villager, preventing the "not enough reserve for due meals" violations.