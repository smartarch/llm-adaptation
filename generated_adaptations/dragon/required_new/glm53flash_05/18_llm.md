Two games are lost due to insufficient damage output. I'll improve by (a) spawning multiple warrior pairs per step when wheat allows, (b) growing the population with farmers early when there are few villagers, and (c) adding an endgame "all-in" rule: when the Dragon is nearly dead, even farmers travel to the cave to finish it off (avoiding wasted time in a lost race against the clock).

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
        remaining_wheat = wheat - len(eat_ids)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2) spawn: grow warriors as much as affordable; bootstrap economy if tiny
        spawn_ids = []
        if len(idle) >= 2:
            if n_all <= 3 and step <= 4 and remaining_wheat >= 10:
                candidates = sorted(idle, key=lambda c: 1 if c.role == "Warrior" else 0)
                spawn_ids = [id(candidates[0]), id(candidates[1])]
                remaining_wheat -= 10
                idle = [c for c in idle if id(c) not in spawn_ids]
            while (len(idle) >= 2 and remaining_wheat >= 12 + n_all):
                candidates = sorted(idle, key=lambda c: 0 if c.role == "Farmer" else 1)
                pair = [id(candidates[0]), id(candidates[1])]
                spawn_ids += pair
                remaining_wheat -= 12
                idle = [c for c in idle if id(c) not in pair]
                if len(spawn_ids) >= 4:  # cap spawns per step
                    break

        # 3) raid with all warriors when economy is safe
        economy_ok = remaining_wheat >= n_all + 2

        # endgame: dragon nearly dead -> everyone who can safely travel joins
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
            elif all_in and c.steps_since_meal <= 2 and not economy_ok is None:
                # finish the dragon: farmers join the assault
                if dragon_hp > incoming:
                    incoming += 3 if c.role == "Warrior" else 1
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "farm")
```