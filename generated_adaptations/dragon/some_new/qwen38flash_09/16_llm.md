

Looking at the failures:

1. **seed=3**: `push` exception at `dragon_hp <= 6` lets villagers stay in cave at ssm=4, but the rule requires them to leave (travel 1 step → arrive ssm=5 → eat; if they stay, they'd hit ssm=6). Must ALWAYS send ssm≥4 from cave to village.

2. **no_initial_warriors**: Spawning is blocked by the reserve check. When 0 warriors exist, we must spawn immediately — skip reserve logic and just need `wheat >= spawn_cost`. Also send farmers to cave as fallback attackers.

Key fixes:
- Remove `push` — cave villagers at ssm≥4 ALWAYS go to village
- When `total_warriors == 0`: spawn warrior if `wheat >= cost`, ignoring reserve
- When 0 warriors in cave: send farmers to attack (1 dmg prevents regen)
- Keep the wheat reserve for non-emergency spawns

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
        total_farmers = len(farmers)
        total_villagers = total_warriors + total_farmers

        assign = {}

        # P1: EAT — ssm >= 4 must eat (travel+eat next step keeps them safe)
        num_eat = 0
        eat_ids = set()
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 4 and num_eat < wheat:
                assign[id(v)] = "eat"
                eat_ids.add(id(v))
                num_eat += 1

        # Count future imminent eaters for wheat reserve
        reserve = 0
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 3 and id(v) not in eat_ids:
                reserve += 1
        for c in warriors + farmers:
            if c.location == "Cave" and c.steps_since_meal >= 3:
                reserve += 1

        # P2: SPAWN
        free = [i for i in range(n) if id(components[i]) not in assign]
        spawn_type = None
        need_emergency = (total_warriors == 0)

        if need_emergency:
            spawn_type = "warrior"
        elif total_villagers < 5 and total_warriors >= 2:
            spawn_type = "farmer"
        elif total_warriors < 7:
            spawn_type = "warrior"
        elif total_villagers < 5:
            spawn_type = "farmer"

        if spawn_type and len(free) >= 2:
            cost = 12 if spawn_type == "warrior" else 10
            if need_emergency:
                # Critical: spawn regardless of reserve, just need cost
                ok = wheat >= num_eat + cost
            else:
                ok = wheat >= num_eat + cost + reserve
            if ok:
                sorted_free = sorted(free, key=lambda i: (
                    components[i].role == "Warrior",
                    components[i].steps_since_meal,
                ))
                assign[id(components[sorted_free[0]])] = f"spawn {spawn_type}"
                assign[id(components[sorted_free[1]])] = f"spawn {spawn_type}"
                free = [i for i in free if id(components[i]) not in assign]

        # P3: GO TO CAVE
        endgame = dragon_hp <= 40
        warriors_in_cave = sum(1 for w in warriors if w.location == "Cave")
        for i in free:
            v = components[i]
            if v.hp <= 1:
                continue
            if v.steps_since_meal <= 2:
                if v.role == "Warrior":
                    assign[id(v)] = "cave"
                elif endgame:
                    assign[id(v)] = "cave"
                elif total_warriors == 0 or (warriors_in_cave == 0 and total_warriors <= 2):
                    # No attackers in cave: send farmer to prevent dragon regen
                    assign[id(v)] = "cave"

        # P4: Everyone else farms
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
                # Travel 1 step → arrive village ssm=5 → eat. SAFE.
                # If we stay: ssm hits 5 or 6 → starvation risk. MUST leave.
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```