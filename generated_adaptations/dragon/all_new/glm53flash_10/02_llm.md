## Strategy Description

The strategy balances economy, feeding, and combat:

**In the Cave:**
- Any villager whose `steps_since_meal >= 4` returns to the Village (travel takes 1 step, so they can still eat before starving at 6).
- Everyone else attacks the Dragon — this is crucial, because if nobody attacks for even one step, the Dragon regenerates 5 HP, undoing progress.

**In the Village:**
- Any villager with `steps_since_meal >= 5` eats immediately (highest priority — starving villagers can't fight and eventually die).
- Warriors: if the number of warriors currently in the Cave is below the target attack force (3, raised to 5 when the Dragon is low on HP to finish it off), they travel to the Cave; otherwise they farm (warriors still produce 2 wheat).
- Farmers: if wheat is plentiful and we have few villagers, two farmers/warriors are assigned to spawn a new villager (prefer warriors while we need fighters, farmers when the workforce is small); otherwise they farm to build up the wheat stock needed for spawning and meals.

Spawning is throttled so we never spend wheat needed for meals (wheat is only spent on spawning when there's a comfortable surplus).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_cave(self, components, environment, group_ids, step: int):
        ids = {g: group_ids[i] for i, g in enumerate(group_ids)} if isinstance(group_ids, list) else {g: g for g in group_ids}
        # handle both list-of-names and list-of-ids forms
        name_to_id = {}
        for item in group_ids:
            name_to_id[item] = item
        # If group_ids are names, use them directly; if they are ids with names, map by name attribute if present
        def gid(name):
            if name in name_to_id:
                return name_to_id[name]
            for item in group_ids:
                n = getattr(item, "name", None)
                if n == name:
                    return item
            return name

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, gid("village"))
            else:
                environment.assign_group(c, gid("attack"))

    def assign_in_village(self, components, environment, group_ids, step: int):
        def gid(name):
            for item in group_ids:
                if item == name:
                    return item
                if getattr(item, "name", None) == name:
                    return item
            return name

        g_eat = gid("eat")
        g_cave = gid("cave")
        g_farm = gid("farm")
        g_spawn_w = gid("spawn warrior")
        g_spawn_f = gid("spawn farmer")

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        warriors_total = len(environment.warriors)
        farmers_total = len(environment.farmers)
        total = warriors_total + farmers_total

        target_attackers = 5 if dragon_hp <= 40 else 3

        spawn_w_used = 0
        spawn_f_used = 0

        # First pass: everyone who must eat eats.
        to_decide = []
        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, g_eat)
            else:
                to_decide.append(c)

        # Reserve wheat for meals of those not eating now (they will need to eat soon).
        # Conservative reserve: everyone alive needs ~1 wheat within a few steps.
        reserve = total - len(to_decide)  # those eating now consume already
        available = wheat - reserve

        for c in to_decide:
            if c.role == "Warrior":
                if warriors_in_cave < target_attackers:
                    environment.assign_group(c, g_cave)
                    warriors_in_cave += 1
                    continue
                # maybe spawn more warriors if surplus wheat
                if (spawn_w_used + 1) % 2 == 0 and available >= 12 + 5:
                    environment.assign_group(c, g_spawn_w)
                    spawn_w_used += 1
                    available -= 12
                elif available >= 12 + 12 and warriors_total < 8:
                    environment.assign_group(c, g_spawn_w)
                    spawn_w_used += 1
                    available -= 12
                    warriors_total += 1
                else:
                    environment.assign_group(c, g_farm)
            else:  # Farmer
                # Keep the workforce growing when wheat is plentiful
                if farmers_total < 4 and available >= 10 + 12 and (spawn_f_used + 1) % 2 == 0:
                    environment.assign_group(c, g_spawn_f)
                    spawn_f_used += 1
                    available -= 10
                    farmers_total += 1
                elif farmers_total < 4 and available >= 10 + 20:
                    environment.assign_group(c, g_spawn_f)
                    spawn_f_used += 1
                    available -= 10
                    farmers_total += 1
                else:
                    environment.assign_group(c, g_farm)
```

Key points of the implementation:

- **Eating first**: villagers at `steps_since_meal >= 5` are sent to `eat` before anything else, guaranteeing no one starves.
- **Rotation home**: cave villagers head back at `steps_since_meal >= 4`, so travel time (1 step) still lets them eat by step 5–6.
- **No regeneration**: all healthy cave villagers always `attack`, preventing the Dragon's 5 HP/step regeneration.
- **Economy**: surplus wheat (after a meal reserve) is spent on spawning — warriors to grow the attack force, farmers if the workforce is thin — while the rest farm to keep income flowing.