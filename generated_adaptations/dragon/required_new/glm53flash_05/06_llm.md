The failures are all "didn't kill the Dragon in 30 steps" — the strategy is too conservative. I'll make it more aggressive: send warriors to the cave with a lower wheat buffer, spawn new warriors sooner, and stagger cave returns so the Dragon is always under attack (preventing regeneration, which wastes damage).

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        # count how many others can keep attacking if this one leaves
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)

        # 1) feeding: hungriest first, limited by available wheat
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= 3),
            key=lambda c: -c.steps_since_meal,
        )
        eat_ids = set(id(c) for c in hungry[:max(0, wheat)])
        remaining_wheat = wheat - len(eat_ids)

        # 2) spawning: aggressive warrior production with any decent surplus
        spawn_ids = []
        if step >= 2 and remaining_wheat >= 16:
            candidates = [c for c in components if id(c) not in eat_ids]
            candidates.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
            if len(candidates) >= 2:
                spawn_ids = [id(candidates[0]), id(candidates[1])]
                remaining_wheat -= 12

        # 3) warriors raid whenever the economy can feed the population for a while
        economy_ok = remaining_wheat >= 2 * n_all + 2
        for c in components:
            if id(c) in eat_ids:
                environment.assign_group(c, "eat")
            elif id(c) in spawn_ids:
                environment.assign_group(c, "spawn warrior")
            elif c.role == "Warrior" and economy_ok:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
```