## Fix and Improvement

The aggressive changes broke the economy: sending warriors out too early and spawning too often starved the farm, and sending farmers to the cave near the end collapsed wheat income. I reverted to a balanced version similar to the original 100%-win strategy, with careful improvements:

- **Early farm build-up** but with a lower threshold (12 wheat instead of 20) so the attack starts sooner.
- **Spawn warriors only when wheat comfortably exceeds the food budget** (≥ 16, keeping a reserve for eating).
- **Eat proactively at `steps_since_meal >= 4`** when wheat is available, so villagers never come close to starving and always stay combat-effective.
- **Endgame farmer reinforcement only when the farm still has enough workers** to sustain food production.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        farmers = [c for c in components if c.role == "Farmer"]
        warriors = [c for c in components if c.role == "Warrior"]
        assigned = set()

        # 1) starving villagers must eat now
        for c in components:
            if c.steps_since_meal >= 5:
                groups["eat"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in farmers if id(c) not in assigned]
        pool_w = [c for c in warriors if id(c) not in assigned]

        # 2) early game: build a wheat reserve before the first strike
        if wheat < 12:
            for c in pool_f + pool_w:
                groups["farm"].append(c)
                assigned.add(id(c))
            self._finalize(groups, environment)
            return

        # 3) send freshly-fed, healthy warriors to the cave
        for c in pool_w:
            if c.steps_since_meal <= 2 and c.hp >= 5:
                groups["cave"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 4) endgame: reinforce with farmers, but only if the economy can spare them
        total_alive = len(environment.farmers) + len(environment.warriors)
        farmers_farming = sum(1 for f in environment.farmers
                              if f.location == "Village")
        if dragon_hp <= 50 and len(pool_f) >= 3 and farmers_farming >= 3:
            for c in pool_f:
                if c.steps_since_meal <= 2 and c.hp >= 4:
                    groups["cave"].append(c)
                    assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]

        # 5) spawn warriors whenever wheat comfortably allows it
        spawnable = pool_f + pool_w
        if wheat >= 16 and len(spawnable) >= 2 and total_alive >= 5:
            groups["spawn warrior"].extend(spawnable[:2])
            for c in spawnable[:2]:
                assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]
            pool_w = [c for c in pool_w if id(c) not in assigned]

        # 6) proactively eat to stay well ahead of the starvation timer
        for c in pool_f + pool_w:
            if c.steps_since_meal >= 4 and wheat >= 4:
                groups["eat"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 7) everyone else farms
        for c in pool_f + pool_w:
            groups["farm"].append(c)

        self._finalize(groups, environment)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        groups = {g: [] for g in group_ids}
        for c in components:
            # travel (1) + eat (1) must fit before the 6-step deadline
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