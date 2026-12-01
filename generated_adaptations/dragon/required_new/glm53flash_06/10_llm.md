## Improvement (conservative)

The previous attempts failed because I changed several things at once and broke the food/spawn economy. This time I keep the proven 100%-win logic and make only two small, safe tweaks to shave off steps:

1. **Lower the early build-up threshold from 20 to 14 wheat** — the attack begins ~1–2 steps earlier while still leaving wheat for spawning and food.
2. **Proactive eating only when wheat is abundant (≥ 10)** — villagers with `steps_since_meal >= 4` eat early, so they never lose combat effectiveness; this is skipped in tight wheat situations so it can't starve the economy.

Everything else (eat-first priority, warrior rotation, spawn rules, cave recall at `steps_since_meal >= 3`) is unchanged from the winning version.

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
        if dragon_untouched and wheat < 14:
            for c in pool_f + pool_w:
                groups["farm"].append(c)
                assigned.add(id(c))
            self._finalize(groups, environment)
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

        # 5) proactive eating when wheat is abundant
        for c in pool_f + pool_w:
            if c.steps_since_meal >= 4 and wheat >= 10:
                groups["eat"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 6) everyone else farms
        for c in pool_f + pool_w:
            groups["farm"].append(c)

        self._finalize(groups, environment)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        for c in components:
            # travel home (1 step) + eat (1 more) must fit before starving
            if c.steps_since_meal >= 3:
                groups["village"].append(c)
            else:
                groups["attack"].append(c)
        self._finalize(groups, environment)

    def _finalize(self, groups, environment):
        for group_name, members in groups.items():
            for c in members:
                environment.assign_group(c, group_name)
```