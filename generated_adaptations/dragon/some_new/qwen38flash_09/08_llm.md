

Looking at the failures, the core issues are:

1. **Warriors die and aren't respawned fast enough** - the wheat reserve was too restrictive, causing "no warriors" gaps
2. **No fallback attack pressure** - when no warriors exist, nobody attacks, dragon regens 5 HP/step
3. **Need much more aggressive spawning** - especially when `total_warriors == 0`

Key fixes:
- **Always spawn warriors** when `total_warriors == 0` and wheat >= 12 and 2+ available villagers
- **Spawn farmers too** when total villagers < 5 (to maintain economy)
- **Send farmers to cave** when no warriors are available (they deal 1 dmg, preventing regen)
- **Reduce wheat reserves** - only reserve enough for imminent meals (ssm >= 4 eaters)
- **Target 6+ warriors**, spawn aggressively when below that threshold

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        all_warriors = list(environment.warriors) if environment.warriors else []
        all_farmers = list(environment.farmers) if environment.farmers else []
        total_warriors = len(all_warriors)
        total_villagers = total_warriors + len(all_farmers)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp if environment.dragon else 100
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        n = len(components)
        assigned = {}  # index -> group name

        # --- 1. EAT: ssm >= 4, eat now (ssm=4 eat resets; ssm=5 travel+eat=safe) ---
        eat_indices = []
        for i in range(n):
            if components[i].steps_since_meal >= 4:
                eat_indices.append(i)

        wheat_rem = wheat
        for i in eat_indices:
            if wheat_rem > 0:
                assigned[i] = "eat"
                wheat_rem -= 1

        # --- 2. SPAWN: aggressive warrior spawning ---
        avail = [i for i in range(n) if i not in assigned]
        num_farmers_in_avail = sum(1 for i in avail if components[i].role == "Farmer")

        # How many farmers will still farm after spawning?
        # We want >= 2 farmers farming for wheat production
        can_spare_farmers = max(0, num_farmers_in_avail - 2)

        spawn_type = None  # None, "warrior", or "farmer"

        if total_warriors == 0 and wheat_rem >= 12 and len(avail) >= 2:
            # CRITICAL: must have warriors ASAP
            spawn_type = "warrior"
        elif total_warriors < 6 and wheat_rem >= 12 and len(avail) >= 2:
            # Build up warrior force
            spawn_type = "warrior"
        elif total_villagers < 5 and wheat_rem >= 10 and can_spare_farmers >= 2:
            # Need more villagers overall, spawn a farmer
            spawn_type = "farmer"

        if spawn_type and len(avail) >= 2:
            cost = 12 if spawn_type == "warrior" else 10
            if wheat_rem >= cost:
                # Pick 2 villagers to consume: prefer farmers (save warriors for combat)
                sorted_avail = sorted(avail, key=lambda i: (
                    components[i].role == "Warrior",
                    components[i].steps_since_meal
                ))
                assigned[sorted_avail[0]] = f"spawn {spawn_type}"
                assigned[sorted_avail[1]] = f"spawn {spawn_type}"
                wheat_rem -= cost

        # --- 3. GO TO CAVE: warriors with ssm <= 2 (will get 1-3 attacks) ---
        # Endgame: everyone goes when dragon is low
        endgame = dragon_hp <= 30

        for i in range(n):
            if i in assigned:
                continue
            v = components[i]
            if v.steps_since_meal <= 2 and v.hp >= 2:
                if v.role == "Warrior":
                    assigned[i] = "cave"
                elif endgame:
                    # Send farmers to attack in endgame (1 dmg each, prevents regen)
                    assigned[i] = "cave"

        # --- 4. FALLBACK: if no warriors exist, send farmers to cave to prevent regen ---
        if total_warriors == 0 and warriors_in_cave == 0:
            for i in range(n):
                if i in assigned:
                    continue
                v = components[i]
                if v.steps_since_meal <= 3 and v.hp >= 2:
                    assigned[i] = "cave"
                    break  # just send one or two to prevent regen

        # --- 5. FARM: everyone else ---
        for i in range(n):
            if i not in assigned:
                assigned[i] = "farm"

        for i, v in enumerate(components):
            environment.assign_group(v, assigned[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        all_warriors = list(environment.warriors) if environment.warriors else []
        all_farmers = list(environment.farmers) if environment.farmers else []
        total_warriors = len(all_warriors)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")
        dragon_hp = environment.dragon.hp if environment.dragon else 100

        for v in components:
            if v.steps_since_meal >= 4:
                # Must leave: travel 1 step → arrive village ssm=5 → eat. Safe (starve at 6).
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                # Very fragile, retreat to avoid being eaten (20% chance)
                environment.assign_group(v, "village")
            else:
                # ATTACK: every step without attack = +5 HP dragon regen
                environment.assign_group(v, "attack")
```