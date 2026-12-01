

Looking at the test failures, the core problems are:

1. **Wheat check too restrictive** - my `future_eaters + 3` buffer prevented spawning when it shouldn't
2. **No warrior spawning during gaps** - when warriors die in cave, the wheat check blocks immediate respawn
3. **Dragon never dies** - not enough continuous attack pressure

The key fix: simplify wheat accounting to just `wheat >= num_eaters + spawn_cost`. Farming produces wheat every step, so the economy sustains itself. Also prioritize: if 0 warriors → spawn warrior immediately; if < 5 villagers → spawn farmer; else → build warriors toward 6.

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

        assign = {}  # id -> group

        # P1: Eat - ssm >= 4 means will hit 6 soon; eat now to be safe
        num_eat = 0
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 4 and num_eat < wheat:
                assign[id(v)] = "eat"
                num_eat += 1

        # P2: Spawn
        free = [i for i in range(n) if id(components[i]) not in assign]

        # Decide what to spawn
        spawn_type = None
        if total_warriors == 0 and len(free) >= 2 and wheat >= num_eat + 12:
            spawn_type = "warrior"
        elif total_villagers < 5 and len(free) >= 2 and wheat >= num_eat + 10:
            # Prefer spawning warrior if we're low on them
            if total_warriors < 3 and wheat >= num_eat + 12:
                spawn_type = "warrior"
            else:
                spawn_type = "farmer"
        elif total_warriors < 6 and len(free) >= 2 and wheat >= num_eat + 12:
            spawn_type = "warrior"

        if spawn_type:
            cost = 12 if spawn_type == "warrior" else 10
            # Pick 2 villagers to consume, preferring farmers (keep warriors for combat)
            sorted_free = sorted(free, key=lambda i: (
                components[i].role == "Warrior",  # farmers first
                components[i].steps_since_meal,
            ))
            assign[id(components[sorted_free[0]])] = f"spawn {spawn_type}"
            assign[id(components[sorted_free[1]])] = f"spawn {spawn_type}"
            free = [i for i in free if id(components[i]) not in assign]

        # P3: Send to cave
        endgame = dragon_hp <= 40
        for i in free:
            v = components[i]
            if v.hp <= 1:
                continue
            if v.steps_since_meal <= 2:
                if v.role == "Warrior":
                    assign[id(v)] = "cave"
                elif endgame:
                    assign[id(v)] = "cave"
                elif total_warriors == 0 and total_villagers > 4:
                    # No warriors: send farmer to prevent dragon regen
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
                # Travel to village (arrive ssm=5), eat next step. Safe.
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```