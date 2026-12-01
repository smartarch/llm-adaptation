The 100% win rate shows the strategy is sound — the only bug is wheat accounting: the engine apparently processes spawning *before* eating, so my budget (which subtracted meals first) could overspend. I'll use the raw wheat stock as the budget for spawn decisions (conservative), and make sure each villager is only used once.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)
        dragon_hp = environment.dragon.hp

        # 1) feed anyone at 4+ (hungriest first), limited by wheat
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= 4),
            key=lambda c: -c.steps_since_meal,
        )
        eat_ids = set(id(c) for c in hungry[:max(0, wheat)])
        n_eat = len(eat_ids)

        # 2) spawn budget: engine spends spawn wheat before meals, so budget on raw wheat
        budget = wheat
        idle = [c for c in components if id(c) not in eat_ids]
        spawn_ids = []
        used = set()
        if len(idle) >= 2:
            if n_all <= 3 and step <= 4 and budget >= 10 + n_eat:
                candidates = sorted(idle, key=lambda c: 1 if c.role == "Warrior" else 0)
                pair = [id(candidates[0]), id(candidates[1])]
                spawn_ids += pair
                used.update(pair)
                budget -= 10
                idle = [c for c in idle if id(c) not in used]
            while len(idle) >= 2 and budget >= 12 + n_eat + n_all:
                candidates = sorted(idle, key=lambda c: 0 if c.role == "Farmer" else 1)
                pair = [id(candidates[0]), id(candidates[1])]
                spawn_ids += pair
                used.update(pair)
                budget -= 12
                idle = [c for c in idle if id(c) not in used]
                if len(spawn_ids) >= 4:
                    break

        # 3) raid with all warriors when economy is safe
        economy_ok = budget >= n_all + 2

        raiders_in_cave = [w for w in environment.warriors if w.location == "Cave"]
        incoming = 3 * len(raiders_in_cave)
        all_in = dragon_hp > 0 and dragon_hp <= incoming + 4

        for c in components:
            if id(c) in eat_ids:
                environment.assign_group(c, "eat")
            elif id(c) in spawn_ids:
                environment.assign_group(c, "spawn warrior")
            elif c.role == "Warrior" and economy_ok:
                environment.assign_group(c, "cave")
            elif all_in and c.steps_since_meal <= 2:
                if dragon_hp > incoming:
                    incoming += 3 if c.role == "Warrior" else 1
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "farm")
```