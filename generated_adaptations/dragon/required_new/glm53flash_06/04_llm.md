## Improved Strategy

Key changes to kill the Dragon faster:

1. **Start attacking much earlier** — waiting until 20 wheat was too slow. Warriors attack once there is a small wheat buffer (~10), so farming continues to fund spawning.
2. **Continuous pressure** — the Dragon regenerates 5 HP per unattacked step, so attacks must never pause. Warriors are rotated home only when needed for food (margin of 3 steps covers travel + eating), and freshly fed warriors go straight back.
3. **Aggressive warrior spawning** — as soon as wheat allows (12 + small buffer), two villagers (preferring farmers, keeping hunters hunting) spawn a warrior. Population growth compounds damage.
4. **Farmers join the assault late** — when the Dragon is close to death, spare farmers reinforce the cave; 1 damage each still outpaces regeneration and shortens the kill.
5. **Safety** — anyone at `steps_since_meal >= 5` eats immediately; in the cave, anyone at `>= 3` heads home.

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

        # 2) send freshly-fed, healthy warriors to the cave (even early game)
        for c in pool_w:
            if c.steps_since_meal <= 2 and c.hp >= 5:
                groups["cave"].append(c)
                assigned.add(id(c))
        pool_f = [c for c in pool_f if id(c) not in assigned]
        pool_w = [c for c in pool_w if id(c) not in assigned]

        # 3) endgame: send spare farmers to finish the Dragon
        if dragon_hp <= 60 and len(pool_f) >= 2:
            for c in pool_f:
                if c.steps_since_meal <= 2 and c.hp >= 3:
                    groups["cave"].append(c)
                    assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]

        # 4) spawn warriors aggressively whenever affordable
        spawnable = pool_f + pool_w
        if wheat >= 16 and len(spawnable) >= 2:
            groups["spawn warrior"].extend(spawnable[:2])
            for c in spawnable[:2]:
                assigned.add(id(c))
            pool_f = [c for c in pool_f if id(c) not in assigned]
            pool_w = [c for c in pool_w if id(c) not in assigned]

        # 5) remaining hungry-ish villagers eat to stay ahead of the timer
        for c in pool_f + pool_w:
            if c.steps_since_meal >= 4 and wheat >= 4:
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