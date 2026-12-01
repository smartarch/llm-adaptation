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
        total_farmers = len(all_farmers)
        total_villagers = total_warriors + total_farmers
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp if environment.dragon else 100

        n = len(components)
        assign = ["farm"] * n  # default: everyone farms

        # --- Phase 1: Eat (ssm >= 4 to be safe) ---
        eat_indices = []
        for i, v in enumerate(components):
            if v.steps_since_meal >= 4:
                eat_indices.append(i)

        wheat_left = wheat
        assigned_eat = set()
        for i in eat_indices:
            if wheat_left > 0:
                assign[i] = "eat"
                assigned_eat.add(i)
                wheat_left -= 1

        # --- Phase 2: Estimate future meal needs to reserve wheat ---
        # Villagers at ssm=3 who don't eat will be ssm=4 next step (eat in 2 steps)
        # Cave warriors at ssm=4 will go to village, arrive ssm=5, must eat
        cave_at_high_ssm = sum(
            1 for w in all_warriors
            if w.location == "Cave" and w.steps_since_meal >= 3
        )
        cave_farmers_high = sum(
            1 for f in all_farmers
            if f.location == "Cave" and f.steps_since_meal >= 3
        )
        estimated_future_meals = cave_at_high_ssm + cave_farmers_high

        # --- Phase 3: Spawn warriors aggressively ---
        spawn_indices = set()
        num_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # Want up to 6 warriors; always spawn if 0 warriors exist
        need_warriors = (total_warriors == 0 or total_warriors < 6)

        if need_warriors:
            non_eat_non_spawn = [i for i in range(n) if assign[i] == "farm"]
            # Keep at least 2 villagers farming to produce wheat
            max_spawnable = max(0, len(non_eat_non_spawn) - 2)

            # Wheat check: need 12 for spawn + reserve for future meals
            if wheat_left >= 12 + estimated_future_meals and max_spawnable >= 2:
                # Prefer farmers with lower ssm (they need to eat soon anyway)
                spawnable = sorted(
                    non_eat_non_spawn,
                    key=lambda i: (components[i].role == "Warrior",
                                   components[i].steps_since_meal)
                )
                chosen = spawnable[:2]
                for idx in chosen:
                    spawn_indices.add(idx)
                wheat_left -= 12

        # --- Phase 4: Send warriors to cave (ssm <= 2 for at least 1 attack) ---
        cave_indices = set()
        for i in range(n):
            if assign[i] != "farm":
                continue
            v = components[i]
            if v.steps_since_meal <= 2 and v.hp >= 2:
                if v.role == "Warrior":
                    cave_indices.add(i)
                elif total_warriors < 3:
                    cave_indices.add(i)

        # Endgame: rush everyone with low ssm
        if dragon_hp <= 15:
            for i in range(n):
                if assign[i] == "farm" and components[i].steps_since_meal <= 3 and components[i].hp >= 2:
                    cave_indices.add(i)

        # --- Phase 5: Final assignment (overwrite defaults) ---
        for i in range(n):
            if i in assigned_eat:
                continue  # already "eat"
            elif i in spawn_indices:
                assign[i] = "spawn warrior"
            elif i in cave_indices:
                assign[i] = "cave"
            # else: stays "farm" (default)

        for i, v in enumerate(components):
            environment.assign_group(v, assign[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        for v in components:
            if v.steps_since_meal >= 4:
                # Must leave: arrive village at ssm=5, eat immediately. ssm never hits 6.
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                # Too fragile, risk being eaten (20% chance)
                environment.assign_group(v, "village")
            else:
                # Attack! Prevents dragon from regenerating 5 HP/step.
                environment.assign_group(v, "attack")