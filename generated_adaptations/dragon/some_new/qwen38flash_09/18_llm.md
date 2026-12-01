

The core issue is that when warriors die in the cave (dragon kills them), the wheat check blocks respawning, causing long gaps with no attackers where the dragon regenerates 5 HP/step. The fix: when 0 warriors exist, **prioritize spawning over eating** (villagers can go one extra step), and **send farmers to cave** as backup attackers to prevent regen.

Key changes:
- When 0 warriors: only eat at ssm≥5 (save 1 step of wheat), spawn immediately
- When 0 warriors in cave: send farmers to prevent 5 HP/step regen
- Simpler, less restrictive wheat checks for emergency spawning
- Target 7 warriors for sustained attack pressure

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        n = len(components)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp if environment.dragon else 100

        warriors = list(environment.warriors) if environment.warriors else []
        farmers = list(environment.farmers) if environment.farmers else []
        total_warriors = len(warriors)
        total_villagers = total_warriors + len(farmers)
        warriors_in_cave = sum(1 for w in warriors if w.location == "Cave")

        assign = {}

        # If no warriors at all, prioritize spawning over eating.
        # Villagers at ssm=4 can wait 1 more step (starve at 6), so eat at 5.
        eat_threshold = 5 if total_warriors == 0 else 4

        # P1: EAT
        num_eat = 0
        eat_ids = set()
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= eat_threshold and num_eat < wheat:
                assign[id(v)] = "eat"
                eat_ids.add(id(v))
                num_eat += 1

        # P2: SPAWN - aggressive when low on warriors
        free = [i for i in range(n) if id(components[i]) not in assign]

        spawn_type = None
        if total_warriors == 0:
            spawn_type = "warrior"
        elif total_warriors < 7:
            spawn_type = "warrior"
        elif total_villagers < 5:
            spawn_type = "farmer"

        if spawn_type and len(free) >= 2:
            cost = 12 if spawn_type == "warrior" else 10
            # Simple check: can we afford eaters + spawn?
            if wheat >= num_eat + cost:
                sorted_free = sorted(free, key=lambda i: (
                    components[i].role == "Warrior",
                    components[i].steps_since_meal,
                ))
                assign[id(components[sorted_free[0]])] = f"spawn {spawn_type}"
                assign[id(components[sorted_free[1]])] = f"spawn {spawn_type}"
                free = [i for i in free if id(components[i]) not in assign]

        # P3: GO TO CAVE
        endgame = dragon_hp <= 40
        no_attackers = (warriors_in_cave == 0 and total_warriors == 0)

        for i in free:
            v = components[i]
            if v.hp <= 1:
                continue
            if v.steps_since_meal <= 2:
                if v.role == "Warrior":
                    assign[id(v)] = "cave"
                elif endgame:
                    assign[id(v)] = "cave"
                elif no_attackers and v.hp >= 2:
                    # No one attacking: send farmer (1 dmg prevents regen)
                    assign[id(v)] = "cave"
                elif warriors_in_cave == 0 and v.role == "Warrior":
                    assign[id(v)] = "cave"

        # P4: Farm
        for i in range(n):
            v = components[i]
            if id(v) not in assign:
                assign[id(v)] = "farm"

        for v in components:
            environment.assign_group(v, assign[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        for v in components:
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```