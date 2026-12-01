

The core issue is that after eating + spawning, there's not enough wheat for villagers who will need to eat NEXT step. I need to properly compute wheat at end of step (after all meals, spawning, and farming) and ensure it covers next step's meal obligations.

My approach:
1. Assign eaters first
2. Tentatively assign all remaining villagers to cave/farm
3. Compute wheat after meals + farming (no spawn yet)
4. If spawning is needed, check if wheat still covers future meals after the spawn cost + lost farming
5. If not enough, skip the spawn (or skip sending to cave to keep more farmers)
6. Always send cave villagers at ssm≥4 to village
7. When 0 warriors, spawn aggressively (lower eat threshold to 5, skip reserve check)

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

        # --- Phase 1: Eat (ssm >= 4) ---
        eat_ids = set()
        num_eat = 0
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 4 and num_eat < wheat:
                eat_ids.add(id(v))
                num_eat += 1

        # --- Phase 2: Decide spawn type ---
        free_after_eat = [i for i in range(n) if id(components[i]) not in eat_ids]

        spawn_type = None
        emergency = (total_warriors == 0)
        if emergency:
            spawn_type = "warrior"
        elif total_warriors < 7:
            spawn_type = "warrior"
        elif total_villagers < 5:
            spawn_type = "farmer"

        # Count how many meals will be needed in next 2 steps
        # (village villagers at ssm==3 who will be ssm==4 next step,
        #  cave villagers at ssm>=3 who will return and need to eat)
        meals_soon = 0
        for i in range(n):
            v = components[i]
            if v.steps_since_meal >= 3 and id(v) not in eat_ids:
                meals_soon += 1
        for c in warriors + farmers:
            if c.location == "Cave" and c.steps_since_meal >= 3:
                meals_soon += 1

        # --- Phase 3: Try spawn ---
        spawn_ids = set()
        if spawn_type and len(free_after_eat) >= 2:
            cost = 12 if spawn_type == "warrior" else 10
            # Sort: prefer consuming farmers (keep warriors for combat)
            sorted_free = sorted(free_after_eat, key=lambda i: (
                components[i].role == "Warrior",
                components[i].steps_since_meal,
            ))
            use0, use1 = sorted_free[0], sorted_free[1]

            # Compute wheat after eat + spawn + farming (without spawn: just eat + farm)
            # Farmers remaining after consuming 2: everyone in free_after_eat except use0, use1
            # Those not going to cave will farm
            remaining = [i for i in free_after_eat if i != use0 and i != use1]
            # Assume all remaining who aren't going to cave farm; estimate farming output
            # (conservative: assume warriors remaining might go to cave, so only count farmers)
            farm_produced = 0
            for i in remaining:
                v = components[i]
                if v.role == "Farmer":
                    farm_produced += 5
                elif v.role == "Warrior":
                    # Warriors may go to cave (produce 0) or farm (produce 2). Assume 0.
                    pass
            wheat_after_spawn = wheat - num_eat - cost + farm_produced

            if emergency:
                ok = wheat >= num_eat + cost
            else:
                ok = wheat_after_spawn >= meals_soon

            if ok:
                spawn_ids = {id(components[use0]), id(components[use1])}

        # --- Phase 4: Go to cave ---
        cave_ids = set()
        endgame = dragon_hp <= 40
        warriors_in_cave = sum(1 for w in warriors if w.location == "Cave")

        for i in range(n):
            v = components[i]
            vid = id(v)
            if vid in eat_ids or vid in spawn_ids:
                continue
            if v.hp <= 1:
                continue
            if v.steps_since_meal <= 2:
                if v.role == "Warrior":
                    cave_ids.add(vid)
                elif endgame:
                    cave_ids.add(vid)
                elif warriors_in_cave == 0 and v.role == "Warrior":
                    cave_ids.add(vid)
                elif total_warriors == 0 and v.role == "Farmer":
                    # No warriors: send farmer to attack (1 dmg prevents regen)
                    cave_ids.add(vid)

        # --- Phase 5: Final assignment ---
        for i, v in enumerate(components):
            vid = id(v)
            if vid in eat_ids:
                environment.assign_group(v, "eat")
            elif vid in spawn_ids:
                environment.assign_group(v, f"spawn {spawn_type}")
            elif vid in cave_ids:
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        for v in components:
            if v.steps_since_meal >= 4:
                # Travel 1 step → arrive village ssm=5 → eat. Safe.
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```