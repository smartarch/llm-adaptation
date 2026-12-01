**Changes to speed up the win (~23.3 → hopefully lower):**

- **Earlier commitment:** start the all-out warrior assault at 3 warriors instead of 4 (killing the Dragon faster matters more than a bigger bench, since the Dragon regenerates when unattacked).
- **Lower spawn cap:** stop spawning at 5 warriors instead of 6 — extra spawn cycles delay the assault; reinvest that time in attacking.
- **Earlier probe:** a single warrior probes the Dragon as soon as we have any warrior and wheat is safe, so regeneration never starts.
- **Bigger endgame push threshold** stays, so the final blow is delivered by everyone available.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = environment.warriors + environment.farmers
        num_warriors = len(environment.warriors)
        n_all = len(all_villagers)

        # Reserve: everyone (anywhere) who will need a meal within ~2 steps
        reserve = max(sum(1 for v in all_villagers if v.steps_since_meal >= 3), 1)

        committed = num_warriors >= 3 or step >= 8
        endgame = dragon_hp <= 30 or (step >= 26 and dragon_hp < 100)

        assigned = set()
        eating = []
        others = []

        for c in components:
            if c.steps_since_meal >= 4 and wheat - len(eating) >= 1:
                eating.append(c)
            else:
                others.append(c)

        for c in eating:
            environment.assign_group(c, "eat")
            wheat -= 1
            assigned.add(id(c))

        pool = list(others)
        spawns = []

        # Spawn warriors while building up (never dipping into meal reserve)
        while (len(pool) >= 2 and wheat - reserve >= 12
               and not endgame and num_warriors + len(spawns) < 5):
            spawns.append(("spawn warrior", pool.pop(0), pool.pop(0)))
            wheat -= 12

        # Optional hint: when population < 5 and wheat is plentiful, spawn anyway
        if (not spawns and n_all < 5 and len(pool) >= 2
                and wheat - reserve - n_all >= 10):
            group = "spawn warrior" if num_warriors < 5 else "spawn farmer"
            cost = 12 if group == "spawn warrior" else 10
            spawns.append((group, pool.pop(0), pool.pop(0)))
            wheat -= cost

        for group, a, b in spawns:
            environment.assign_group(a, group)
            environment.assign_group(b, group)
            assigned.add(id(a))
            assigned.add(id(b))

        # Decide who attacks and who farms
        to_cave = []
        to_farm = []
        cave_count = len([v for v in all_villagers if v.location == "Cave"])

        for c in pool:
            if dragon_hp <= 30 and c.hp >= 2:
                to_cave.append(c)
            elif committed and c.role == "Warrior" and c.hp >= 2:
                to_cave.append(c)
            elif c.role == "Warrior" and c.hp >= 2 and wheat >= 6 and cave_count == 0:
                # One probing warrior keeps the Dragon from regenerating
                to_cave.append(c)
            else:
                to_farm.append(c)

        # Economy safety: keep at least 2 farmers farming unless desperate endgame
        if len(to_farm) < 2 and n_all >= 4 and not (dragon_hp <= 30):
            for c in list(to_cave):
                if len(to_farm) >= 2:
                    break
                if c.role == "Farmer":
                    to_cave.remove(c)
                    to_farm.append(c)

        for c in to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))
        for c in to_farm:
            environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                # Leave early enough to arrive home and eat before starving
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```