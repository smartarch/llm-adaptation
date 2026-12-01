To win faster, the key lever is getting more damage output earlier: start the attack as soon as we have **one** warrior (that's already enough to stop the dragon's 5 HP/step regeneration and net +3/step), spawn warriors aggressively in the buildup (warriors are what actually kill), skip spawning once the attack has started, and send fed farmers as extra support attackers whenever they'd otherwise just farm.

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
        elif len(environment.warriors) >= 1:
            self.attack_started = True

    def _num_villagers(self, environment):
        return len(environment.warriors) + len(environment.farmers)

    def _spawn_assignments(self, candidates, environment):
        """Spawn pairs of villagers from surplus wheat; returns dict c->group."""
        assignments = {}
        total = self._num_villagers(environment)
        if total >= self.max_population or len(candidates) < 2:
            return assignments
        if self.attack_started:
            # during the attack, spawning delays the kill -> don't spawn
            return assignments
        reserve = total  # one meal per existing villager
        wheat = environment.farm.wheat
        # warriors first: they are the kill condition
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

        # 1) eating has absolute priority (buffer of 2 before starvation)
        for c in components:
            if c.steps_since_meal >= 4:
                assignments[c] = "eat"

        remaining = [c for c in components if c not in assignments]

        # 2) spawning during buildup
        spawns = self._spawn_assignments(remaining, environment)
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
            # fed farmers support the attack whenever they would otherwise farm
            for c in farmers:
                if c.steps_since_meal <= 2:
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

Changes for a faster kill:
- **Attack starts with 1 warrior** instead of 2 — a single warrior already out-damages the dragon's regeneration, so no reason to wait for a second one (the `no_initial_warriors` case in particular gains many steps).
- **Warrior-first spawning**: warriors are spawned whenever wheat allows (with the one-meal-per-villager reserve), not just when population ≥ 5 — more warriors earlier means the dragon dies sooner.
- **No spawning during the attack**: spawn groups would idle two villagers for a step; once the kill is underway, everyone useful goes to the cave or farms.
- **Farmer support always**: fed farmers (ssm ≤ 2) join the attack as 1-damage support instead of farming while the dragon is under attack — extra damage directly shortens the fight.