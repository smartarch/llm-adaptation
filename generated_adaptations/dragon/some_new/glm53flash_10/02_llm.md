## Strategy Description

**Phases:**
1. **Buildup (before attacking):** Farmers farm, warriors farm too. Wheat surplus (beyond a food reserve estimated from remaining steps and population) is used to spawn extra warriors in pairs. Eating is prioritized: any villager with `steps_since_meal >= 4` eats immediately (buffer of 2 steps before starvation at 6).
2. **Attack:** Starts once there is enough sustained warrior damage to out-damage the dragon's regeneration (≥ 2 warriors, i.e. > 5 dmg/step), or as a fallback at step 15 (dragon HP only regenerates when *nobody* attacks, so once started we must never stop). If warrior DPS is insufficient, fed farmers are sent as support (1 dmg each).
3. **Rotation:** Warriors in the village go to the cave only when well-fed (`steps_since_meal <= 2`), so they arrive with time to attack. In the cave they attack until `steps_since_meal >= 5`, then head home and eat on arrival (worst case they lose 1 HP once per cycle instead of starving to death). Farmers stay in the village producing food; they only support the attack when warrior DPS is too low, using the same hunger rules.

The dragon's HP is monitored: if it drops below 100, the attack is considered started and is never interrupted (otherwise it regenerates 5 HP/step).

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False
        self.max_population = 10

    # ---------- helpers ----------

    def _check_attack_started(self, environment):
        if environment.dragon.hp < 100:
            self.attack_started = True

    def _warrior_dps_estimate(self, environment):
        # rough sustained dps of warriors currently in / heading to the cave
        dps = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.hp > 0 and w.steps_since_meal <= 5:
                dps += 3
        return dps

    def _food_reserve(self, environment, step):
        # each villager needs roughly one meal per 5 steps for the rest of the game
        total = len(environment.warriors) + len(environment.farmers)
        steps_left = max(0, 30 - step)
        return math.ceil(steps_left / 5) * total

    def _spawn_assignment(self, components, environment, step):
        """Returns a dict component -> group for spawn candidates (pairs)."""
        assignments = {}
        wheat = environment.farm.wheat
        reserve = self._food_reserve(environment, step)
        total = len(environment.warriors) + len(environment.farmers)
        if total >= self.max_population:
            return assignments
        eligible = [c for c in components if c.steps_since_meal <= 2]
        # prefer spawning warriors (more damage), then farmers
        if wheat - reserve >= 12 and len(eligible) >= 2:
            assignments[eligible[0]] = "spawn warrior"
            assignments[eligible[1]] = "spawn warrior"
        elif wheat - reserve >= 22 and len(eligible) >= 2:
            assignments[eligible[0]] = "spawn farmer"
            assignments[eligible[1]] = "spawn farmer"
        return assignments

    # ---------- village ----------

    def assign_in_village(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}
        warriors_here = [c for c in components if c.role == "Warrior"]
        farmers_here = [c for c in components if c.role == "Farmer"]

        # 1) eating has absolute priority
        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            assignments[c] = "eat"

        # 2) during the attack phase, fed warriors rotate back to the cave
        if self.attack_started:
            for c in warriors_here:
                if c in assignments:
                    continue
                if c.steps_since_meal <= 2:
                    assignments[c] = "cave"
                else:
                    assignments[c] = "farm"
            # farmers support the attack only if warrior dps is insufficient
            need_support = self._warrior_dps_estimate(environment) <= 5
            for c in farmers_here:
                if c in assignments:
                    continue
                if need_support and c.steps_since_meal <= 2:
                    assignments[c] = "cave"
                else:
                    assignments[c] = "farm"
        else:
            # buildup: spawn new villagers from surplus wheat
            spawns = self._spawn_assignment(
                [c for c in components if c not in assignments], environment, step)
            assignments.update(spawns)
            for c in components:
                if c not in assignments:
                    assignments[c] = "farm"

        for c, g in assignments.items():
            environment.assign_group(c, g)

    # ---------- cave ----------

    def assign_in_cave(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}
        warriors_here = [c for c in components if c.role == "Warrior"]
        farmers_here = [c for c in components if c.role == "Farmer"]

        if not self.attack_started and step < 15:
            # shouldn't really happen; send everyone home
            for c in components:
                assignments[c] = "village"
        else:
            # hungry villagers head home to eat (worst case they lose 1 HP on arrival)
            for c in components:
                if c.steps_since_meal >= 5:
                    assignments[c] = "village"
            # keep at least one attacker in the cave if possible (avoid regeneration)
            attackers = [c for c in warriors_here
                         if c not in assignments and c.steps_since_meal <= 4]
            if attackers:
                # everyone reasonably fed keeps attacking
                for c in attackers:
                    assignments[c] = "attack"
            for c in warriors_here:
                if c not in assignments:
                    if c.steps_since_meal <= 4:
                        assignments[c] = "attack"
                    else:
                        assignments[c] = "attack"  # push one extra step to avoid a gap
            for c in farmers_here:
                if c not in assignments:
                    if c.steps_since_meal <= 4:
                        assignments[c] = "attack"
                    else:
                        assignments[c] = "village"

        for c, g in assignments.items():
            environment.assign_group(c, g)
```