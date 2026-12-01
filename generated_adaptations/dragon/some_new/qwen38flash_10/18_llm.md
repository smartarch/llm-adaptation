

Looking at the failures, the core issues are:

1. **`no_initial_warriors`**: My spawn logic is too conservative - it doesn't spawn warriors when there are only a few farmers because of the `(n_free - 1) // 2` cap. Need to spawn even when it means temporarily having 0 farmers, since the spawned warrior arrives and can farm next step.
2. **`seed=3`**: Warriors dying without replacement. Need continuous warrior spawning throughout the game.
3. **Optional hints**: When total < 5, ALWAYS spawn if possible - this builds the economy needed to win.

The key insight: spawned villagers arrive and can act next step, so consuming 2 farmers to spawn a warrior doesn't permanently reduce farming capacity.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_cave(self, components, environment, group_ids, step):
        for v in components:
            if v.steps_since_meal >= 4 or v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_w = [w for w in environment.warriors if w.hp > 0]
        all_f = [f for f in environment.farmers if f.hp > 0]
        total_alive = len(all_w) + len(all_f)
        w_in_cave = sum(1 for w in all_w if w.location == "Cave")
        f_in_cave = sum(1 for f in all_f if f.location == "Cave")

        eaters, w_free, f_free = [], [], []
        for v in components:
            if v.steps_since_meal >= 4:
                eaters.append(v)
            elif v.role == "Warrior":
                w_free.append(v)
            else:
                f_free.append(v)

        assigned = set()

        def assign(v, g):
            if id(v) not in assigned:
                environment.assign_group(v, g)
                assigned.add(id(v))

        # 1) Feed hungry
        for v in eaters:
            assign(v, "eat")

        # 2) Compute available surplus after eating
        eat_cost = len(eaters)
        surplus = max(0, wheat - eat_cost)

        # 3) Spawning: use farmers first (preserve warriors for cave)
        spawn_pool = f_free + w_free
        n_pool = len(spawn_pool)
        idx = 0

        # Determine how many warrior pairs to spawn
        # Priority: spawn warriors if we have few warriors or none
        # Constraint: keep at least 1 villager in spawn_pool for farming
        #   BUT if total_alive < 3, we can spend all since spawned ones arrive next step
        target_warriors = 6
        deficit_w = max(0, target_warriors - len(all_w))

        # Max pairs we can form (need 2 per spawn, need 1 left to farm if total >= 3)
        if total_alive <= 2:
            # Very few villagers - can spend 2 on spawning, new one arrives next step
            max_pairs = n_pool // 2
        else:
            # Keep 1 free for farming (the new spawn arrives next step to help)
            max_pairs = max(0, (n_pool - 1) // 2)

        # Spawn warriors
        spawn_w = min(max_pairs, surplus // 12, deficit_w)
        # If no warriors at all, be very aggressive - spawn up to 2 pairs
        if len(all_w) == 0 and n_pool >= 2:
            spawn_w = min(max_pairs, surplus // 12, 2)
        elif len(all_w) <= 2 and n_pool >= 2:
            spawn_w = min(max_pairs, surplus // 12, 2)
        # Otherwise spawn 1 pair per step to replenish losses
        elif deficit_w > 0 and n_pool >= 2 and surplus >= 12:
            spawn_w = min(max_pairs, surplus // 12, 1)

        for i in range(spawn_w):
            assign(spawn_pool[idx], "spawn warrior")
            assign(spawn_pool[idx + 1], "spawn warrior")
            idx += 2
            surplus -= 12

        # Spawn farmers if total < 5 (economic build-up)
        remaining_pool = n_pool - idx
        while total_alive - spawn_w * 2 - spawn_w < 5 and remaining_pool >= 2 and surplus >= 10:
            assign(spawn_pool[idx], "spawn farmer")
            assign(spawn_pool[idx + 1], "spawn farmer")
            idx += 2
            surplus -= 10
            remaining_pool -= 2

        remaining = spawn_pool[idx:]
        rem_w = sorted(
            [v for v in remaining if v.role == "Warrior"],
            key=lambda v: v.steps_since_meal
        )
        rem_f = [v for v in remaining if v.role != "Warrior"]

        # 4) Send warriors to cave
        target_cave = 4
        if dragon_hp <= 25:
            target_cave = 99
        elif dragon_hp <= 40:
            target_cave = 5

        deficit = max(0, target_cave - w_in_cave)

        if step <= 4:
            send_rate = 3
        elif len(all_w) <= 2:
            send_rate = 99
        elif deficit >= 3:
            send_rate = 3
        elif deficit >= 1:
            send_rate = 2
        else:
            send_rate = 1

        send_count = min(len(rem_w), deficit, send_rate)

        for i, v in enumerate(rem_w):
            if i < send_count:
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 5) Farmers: farm, or rush in endgame
        attackers_next = w_in_cave + f_in_cave + send_count
        for v in rem_f:
            if id(v) in assigned:
                continue
            if dragon_hp <= 12:
                assign(v, "cave")
            elif attackers_next == 0 and len(all_w) == 0:
                # No warriors exist - send farmers as chip attackers
                assign(v, "cave")
            else:
                assign(v, "farm")

        # 6) Emergency guarantee
        if attackers_next == 0 and dragon_hp > 3:
            for v in rem_w[send_count:]:
                if id(v) not in assigned:
                    assign(v, "cave")
            for v in rem_f:
                if id(v) not in assigned and v.steps_since_meal < 3:
                    assign(v, "cave")

        # 7) Catch-all
        for v in components:
            if id(v) not in assigned:
                assign(v, "farm")
```