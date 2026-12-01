## Improvement (conservative, two small tweaks)

Building on the passing version (26.3 steps), I make only two safe changes:

1. **Account for warriors in the Cave when reserving wheat for meals** — the reserve now counts all villagers who will need to eat soon (both locations), preventing occasional wheat shortfalls that delayed meals.
2. **Lower the early build-up threshold from 14 to 12 wheat** — the first strike begins ~1 step earlier; 12 wheat still covers the spawn cost plus immediate meals, and farming continues in parallel afterwards.

Everything else is unchanged to preserve the 100% win rate.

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

        # 3) send freshly-fed, healthy warriors to the cave
        for c in pool_w:
            if c.steps_since_meal <= 1 and c.hp >= 4:
                groups["cave"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 4) spawning (reserve wheat for meals due soon, both here and in the Cave)
        all_villagers = environment.farmers + environment.warriors
        meals_due = sum(1 for c in all_villagers if c.steps_since_meal >= 4)
        reserve = max(0, meals_due - 1)  # current wheat already reduced by meals assigned above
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