## Improvement (one targeted tweak)

This time a single, well-reasoned change: **relax the village→cave dispatch condition from `steps_since_meal <= 1` to `<= 2`**.

Previously warriors were only sent to the Cave when they had eaten very recently. The food schedule still works: a warrior dispatched at `steps_since_meal = 2` attacks (→3), is recalled from the Cave at `>= 3`, travels home (→4), and is caught by the proactive-eat rule (or the `>= 5` rule) in the Village — always eating well before the 6-step limit. This gives each warrior roughly **one extra attack step per rotation**, directly speeding up the kill. Everything else stays identical to the passing 26.3-step version.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        wheat = environment.farm.wheat
        dragon_untouched = environment.dragon.hp >= 100

        farmers = [c for c in components if c.role == "Farmer"]
        warriors = [c for c in components if c.role == "Warrior"]

        assigned = set()
        # 1) starving villagers must eat (only if a meal is affordable)
        for c in components:
            if c.steps_since_meal >= 5:
                if wheat >= 1:
                    groups["eat"].append(c)
                    wheat -= 1
                else:
                    groups["farm"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in farmers if id(c) not in assigned]
        pool_w = [c for c in warriors if id(c) not in assigned]

        # 2) early game: build up wheat reserves before first strike
        if dragon_untouched and wheat < 12:
            for c in pool_f + pool_w:
                groups["farm"].append(c)
                assigned.add(id(c))
            self._finalize(groups, environment)
            return

        # 3) send reasonably-fed, healthy warriors to the cave
        #    (dispatched at <=2: attack -> 3, recalled -> travel -> 4, then eat)
        for c in pool_w:
            if c.steps_since_meal <= 2 and c.hp >= 4:
                groups["cave"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 4) spawning (reserve wheat for meals due soon, both here and in the Cave)
        all_villagers = environment.farmers + environment.warriors
        meals_due = sum(1 for c in all_villagers if c.steps_since_meal >= 4)
        reserve = max(0, meals_due - 1)
        spawnable = pool_f + pool_w
        if wheat - reserve >= 14 and len(spawnable) >= 2:
            groups["spawn warrior"].extend(spawnable[:2])
            for c in spawnable[:2]:
                assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]
            pool_w = [c for c in pool_w if id(c) not in assigned]
        elif wheat - reserve >= 12 and len(components) < 6 and len(spawnable) >= 2:
            groups["spawn farmer"].extend(spawnable[:2])
            for c in spawnable[:2]:
                assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]
            pool_w = [c for c in pool_w if id(c) not in assigned]

        # 5) proactive eating when wheat is abundant
        for c in pool_f + pool_w:
            if c.steps_since_meal >= 4 and wheat >= 10:
                groups["eat"].append(c)
                wheat -= 1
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