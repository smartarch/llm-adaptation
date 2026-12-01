## Improvement (minimal, targeted)

One safe change on top of the passing version: **stop spawning warriors when the Dragon is nearly dead** (`hp <= 30`). Spawning takes villagers away from farming/attacking for a step and pays off only if the new warrior has time to fight — in the endgame it just wastes wheat. Instead, that wheat is freed for proactive eating, keeping attackers at full combat strength so the kill lands a bit sooner. Everything else stays exactly as the passing version.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        wheat = environment.farm.wheat
        dragon_untouched = environment.dragon.hp >= 100
        dragon_low = environment.dragon.hp <= 30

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

        # 4) spawning (skip in the endgame — a new warrior won't pay off)
        all_villagers = environment.farmers + environment.warriors
        meals_due = sum(1 for c in all_villagers if c.steps_since_meal >= 4)
        reserve = max(0, meals_due - 1)
        spawnable = pool_f + pool_w
        if not dragon_low:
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

        # 5) proactive eating (eager in the endgame to keep attackers effective)
        eat_threshold = 3 if dragon_low else 4
        wheat_floor = 5 if dragon_low else 10
        for c in pool_f + pool_w:
            if c.steps_since_meal >= eat_threshold and wheat >= wheat_floor:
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