## Fix

Both failures came from the same root cause: my "improvements" broke the food/spawn economy (attacking before enough reserves, spawning too eagerly, and pulling villagers into eat/cave at the wrong times). Rather than patch further, I am reverting to the exact strategy that achieved the 100% win rate (27.3 steps average), keeping only the original logic intact.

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

        # 5) everyone else farms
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