

The remaining failures are due to wheat starvation: my spawn check `wheat >= num_eat + 12` doesn't reserve wheat for villagers with ssm=3 who will need to eat next step. Also, with low initial wheat (15), the dragon isn't killed in 30 steps due to slow warrior buildup.

**Fixes:**
1. **Reserve wheat for imminent eaters**: before spawning, check that enough wheat remains for villagers currently at ssm >= 3 who aren't eating now (they'll need to eat next step).
2. **More aggressive early spawning** when wheat is safe, to reach warrior count faster with low initial wheat.
3. **Don't send villagers to cave when wheat is critically low** — keep them farming to restore economy.
4. **Faster attack cycle**: target 7 warriors so we maintain ~3-4 attackers every step.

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

        assign = {}  # id(v) -> group

        # P1: Eat - ssm >= 4 must eat now (would hit 6 within 2 steps otherwise)
        num_eat = 0
        eat_ids = set()
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 4 and num_eat < wheat:
                assign[id(v)] = "eat"
                eat_ids.add(id(v))
                num_eat += 1

        # Reserve: villagers with ssm >= 3 who aren't eating now will need to
        # eat soon (within 1-2 steps). Reserve 1 wheat each so they aren't
        # starved after we spawn.
        reserve = 0
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 3 and id(v) not in eat_ids:
                reserve += 1
        # Also count cave villagers who'll return and need to eat
        for c in warriors + farmers:
            if c.location == "Cave" and c.steps_since_meal >= 3:
                reserve += 1

        # P2: Spawn
        free = [i for i in range(n) if id(components[i]) not in assign]

        spawn_type = None
        if total_warriors == 0:
            spawn_type = "warrior"
        elif total_villagers < 5 and total_warriors >= 2:
            spawn_type = "farmer"
        elif total_warriors < 7:
            spawn_type = "warrior"
        elif total_villagers < 5:
            spawn_type = "farmer"

        if spawn_type and len(free) >= 2:
            cost = 12 if spawn_type == "warrior" else 10
            # Need: eaters now + spawn cost + reserve for imminent eaters
            if wheat >= num_eat + cost + reserve:
                sorted_free = sorted(free, key=lambda i: (
                    components[i].role == "Warrior",
                    components[i].steps_since_meal,
                ))
                assign[id(components[sorted_free[0]])] = f"spawn {spawn_type}"
                assign[id(components[sorted_free[1]])] = f"spawn {spawn_type}"
                free = [i for i in free if id(components[i]) not in assign]

        # P3: Send to cave. Don't send if wheat economy is fragile.
        endgame = dragon_hp <= 40
        low_wheat = wheat < total_villagers + 5  # can't sustain rotation
        for i in free:
            v = components[i]
            if v.hp <= 1:
                continue
            if v.steps_since_meal <= 2:
                if v.role == "Warrior":
                    # Warriors should attack; only stay if absolutely starving
                    # the economy AND not endgame
                    if low_wheat and not endgame and total_warriors >= 4:
                        continue  # keep farming to recover
                    assign[id(v)] = "cave"
                elif endgame:
                    assign[id(v)] = "cave"
                elif total_warriors == 0 and not low_wheat:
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

        dragon_hp = environment.dragon.hp if environment.dragon else 100
        # Endgame push: at very low dragon HP, attack even when ssm high
        push = dragon_hp <= 6

        for v in components:
            if v.steps_since_meal >= 4 and not push:
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```