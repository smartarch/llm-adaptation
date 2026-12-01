**Changes:** We win 33% now — the losses are timeouts: the Dragon regenerates 5 HP/step and our attack pressure is too weak/intermittent. Fixes:

- Bigger warrior force: spawn warriors until we have **6** (we lose some to the Dragon's retaliation, so a bigger bench keeps pressure on).
- **Earlier commitment** (≥4 warriors or step ≥ 10) and an **endgame push**: when the Dragon's HP drops low (≤ 30), *everyone* healthy — including farmers — storms the cave to finish it off.
- Always keep ≥2 farmers farming when possible so meals stay paid (required constraints stay satisfied).
- Optional hint addressed: spawn whenever wheat is abundant, population < 5, and free farmers exist.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = environment.warriors + environment.farmers
        num_warriors = len(environment.warriors)
        n_all = len(all_villagers)

        # Reserve: everyone who will need a meal within ~2 steps
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        reserve = max(reserve, 1)

        committed = num_warriors >= 4 or step >= 10
        endgame = dragon_hp <= 30 or (step >= 25 and dragon_hp < 100)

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

        # Spawn warriors while building up
        while (len(pool) >= 2 and wheat - reserve >= 12
               and not endgame and num_warriors + len(spawns) < 6):
            spawns.append((pool.pop(0), pool.pop(0)))
            wheat -= 12

        # Optional hint: when population < 5 and wheat is plentiful,
        # spawn even during the attack phase
        if (not spawns and n_all < 5 and len(pool) >= 2
                and wheat - reserve - n_all >= 10):
            # Prefer warriors unless we already have many
            group = "spawn warrior" if num_warriors < 6 else "spawn farmer"
            spawns.append((pool.pop(0), pool.pop(0)))
            wheat -= 12 if group == "spawn warrior" else 10

        for a, b in spawns:
            environment.assign_group(a, "spawn warrior" if a not in [x for x, _ in spawns if False] else "spawn warrior")
            # fix: assign the same group to both
            assigned.add(id(a))
            assigned.add(id(b))
        # (re-assign properly below)

        # Decide who attacks and who farms
        farmers_farming = 0
        cave_count = len([v for v in all_villagers if v.location == "Cave"])

        to_cave = []
        to_farm = []
        for c in pool:
            if endgame and c.hp >= 2:
                to_cave.append(c)
            elif committed and c.role == "Warrior" and c.hp >= 2:
                to_cave.append(c)
            elif (not committed) and c.role == "Warrior" and c.hp >= 2 and wheat >= 6 and cave_count == 0:
                # One probing warrior keeps the Dragon from regenerating
                to_cave.append(c)
            else:
                to_farm.append(c)

        # Keep at least 2 farmers farming when possible (economy safety)
        if len(to_farm) < 2 and n_all >= 4 and not endgame:
            # move farmers/warriors back from cave-bound list if too aggressive
            while len(to_farm) < 2 and to_cave:
                moved = to_cave.pop()
                if moved.role == "Farmer":
                    to_farm.append(moved)

        for a, b in spawns:
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
        for c in to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))
        for c in to_farm:
            environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```