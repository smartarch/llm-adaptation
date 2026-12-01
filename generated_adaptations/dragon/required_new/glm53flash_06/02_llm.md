## Strategy Description

**Village assignment:**
1. Any villager with `steps_since_meal >= 5` is sent to "eat" (highest priority — starving villagers lose HP and can't fight).
2. If the Dragon has not been attacked yet and there is little wheat, everyone farms to build up supplies quickly.
3. Otherwise, warriors (that just ate, aren't starving, and have decent HP) are sent to the "cave".
4. The remaining villagers: if wheat is sufficient (≥ 14, enough for a spawn plus a food buffer), two preferably-farmer villagers form a "spawn warrior" group (warriors are the best dragon-killers). If wheat is high but population is low, spawn farmers instead to grow the workforce.
5. Everyone else farms.

**Cave assignment:**
1. Villagers whose `steps_since_meal >= 3` are sent back to the "village" — travel takes 1 step and eating 1 more, so they comfortably make the 6-step deadline.
2. Everyone else (healthy, well-fed warriors) stays in "attack" to kill the Dragon fast and avoid giving it regeneration steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        wheat = environment.farm.wheat
        dragon_untouched = environment.dragon.hp >= 100

        # Prefer farmers for spawning warriors so warriors can keep hunting
        farmers = [c for c in components if c.role == "Farmer"]
        warriors = [c for c in components if c.role == "Warrior"]

        assigned = set()
        # 1) starving villagers must eat
        for c in components:
            if c.steps_since_meal >= 5:
                groups["eat"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in farmers if id(c) not in assigned]
        pool_w = [c for c in warriors if id(c) not in assigned]

        # 2) early game: build up wheat reserves before first strike
        if dragon_untouched and wheat < 20:
            for c in pool_f + pool_w:
                groups["farm"].append(c)
                assigned.add(id(c))
            self._finalize(groups, components, assigned, environment)
            return

        # 3) send freshly-fed, healthy warriors to the cave
        for c in pool_w:
            if c.steps_since_meal <= 1 and c.hp >= 4:
                groups["cave"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 4) spawning
        spawnable = pool_f + pool_w
        if wheat >= 14 and len(spawnable) >= 2:
            groups["spawn warrior"].extend(spawnable[:2])
            for c in spawnable[:2]:
                assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]
            pool_w = [c for c in pool_w if id(c) not in assigned]
        elif wheat >= 12 and len(components) < 6 and len(spawnable) >= 2:
            groups["spawn farmer"].extend(spawnable[:2])
            for c in spawnable[:2]:
                assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]
            pool_w = [c for c in pool_w if id(c) not in assigned]

        # 5) everyone else farms
        for c in pool_f + pool_w:
            groups["farm"].append(c)

        self._finalize(groups, components, assigned, environment)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        for c in components:
            # travel home (1 step) + eat (1 step) must fit before starving
            if c.steps_since_meal >= 3:
                groups["village"].append(c)
            else:
                groups["attack"].append(c)
        self._finalize(groups, components, set(), environment)

    def _finalize(self, groups, components, assigned, environment):
        for group_name, members in groups.items():
            for c in members:
                environment.assign_group(c, group_name)
        # safety net: anything missed stays farming / attacking by location
        handled = {id(c) for members in groups.values() for c in members}
        for c in components:
            if id(c) not in handled:
                pass  # should not happen, every branch above assigns someone
```