**Strategy description:**

- **Village:** Hungry villagers (`steps_since_meal >= 4`) are sent to "eat" first. Then, with remaining villagers, warriors are sent to the "cave" if the wheat stock is healthy enough to sustain a full cycle (so they can be fed when they return), otherwise they farm temporarily. Farmers mostly "farm"; if wheat is abundant, pairs of villagers go to "spawn warrior" (more warriors = faster kill) and occasionally "spawn farmer" to keep the economy going.
- **Cave:** A villager stays and "attack"s while it has been in the cave for a few steps and isn't close to starving; otherwise it is sent back to the "village" to eat. Attackers stop attacking once the accumulated damage is enough to finish the dragon (they still need to travel home), keeping attacks efficient. Continuous attacking also prevents dragon regeneration.
- Internal per-component memory (keyed by id) tracks cave time and avoids flip-flopping.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._cave_time = {}   # id -> steps spent in cave since arrival

    def assign_in_cave(self, components, environment, group_ids, step):
        ids = set()
        for c in components:
            ids.add(id(c))
            if id(c) not in self._cave_time:
                self._cave_time[id(c)] = 0
        # prune memory
        self._cave_time = {k: v for k, v in self._cave_time.items() if k in ids}

        dragon_hp = environment.dragon.hp
        attackers = [c for c in components if self._cave_time[id(c)] is not None]
        # how much damage remaining attackers (excluding those leaving) can still do
        dmg = sum(3 if c.role == "Warrior" else 1
                  for c in components
                  if c.hp > 0 and c.steps_since_meal < 6
                  and self._cave_time.get(id(c), 0) < 3)

        for c in components:
            t = self._cave_time.get(id(c), 0)
            # go home to eat before starving (travel takes 1 step)
            if c.steps_since_meal >= 4 or t >= 3:
                environment.assign_group(c, "village")
                self._cave_time.pop(id(c), None)
            elif dragon_hp <= dmg:
                # enough damage queued; no point risking more
                environment.assign_group(c, "village")
                self._cave_time.pop(id(c), None)
            else:
                environment.assign_group(c, "attack")
                self._cave_time[id(c)] = t + 1

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        n_all = len(environment.farmers) + len(environment.warriors)
        farmers_all = [f for f in environment.farmers if f.location == "Village"]
        warriors_all = [w for w in environment.warriors if w.location == "Village"]
        warriors_in_cave = [w for w in environment.warriors if w.location == "Cave"]
        dragon_hp = environment.dragon.hp

        # rough upkeep: each villager needs ~1 wheat / 6 steps
        upkeep = max(1, n_all // 5)

        # hungry eat first
        to_eat = [c for c in components if c.steps_since_meal >= 4]
        rest = [c for c in components if c.steps_since_meal < 4]

        # decide spawns
        spawn_farmer = []
        spawn_warrior = []
        budget = wheat - 2 * upkeep  # keep buffer
        if step >= 3:
            while budget >= 12 and len(spawn_warrior) + 2 <= len(rest):
                spawn_warrior.extend([None, None])
                budget -= 12
            while budget >= 10 and len(spawn_farmer) + 2 <= len(rest) - len(spawn_warrior):
                spawn_farmer.extend([None, None])
                budget -= 10

        n_spawn = len(spawn_warrior) + len(spawn_farmer)
        pool = [c for c in rest]

        spawn_ids = []
        if spawn_warrior:
            spawn_ids += [id(pool.pop(0)), id(pool.pop(0))]
        if spawn_farmer:
            spawn_ids += [id(pool.pop(0)), id(pool.pop(0))]

        # warriors attack if the economy can sustain the raid
        send_to_cave = []
        attack_power = 3 * len(warriors_in_cave) + \
            3 * len([w for w in pool if w.role == "Warrior"]) + \
            sum(1 for f in pool if f.role == "Farmer")
        keep_home_if_starving_economy = wheat < upkeep * 6

        for c in pool:
            if id(c) in spawn_ids:
                continue
            if c.role == "Warrior" and not keep_home_if_starving_economy:
                send_to_cave.append(c)
            else:
                # farmers farm; warriors farm only if economy is weak
                pass

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
            elif id(c) in spawn_ids:
                # figure out which spawn group it belongs to
                if id(c) in spawn_ids[:len(spawn_warrior)]:
                    environment.assign_group(c, "spawn warrior")
                else:
                    environment.assign_group(c, "spawn farmer")
            elif c in send_to_cave:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
```