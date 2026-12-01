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

        group_of = {}

        # P1: Must eat – ssm >= 5 means about to starve at step 6
        eat_count = 0
        for v in components:
            if v.steps_since_meal >= 5:
                group_of[id(v)] = "eat"
                eat_count += 1

        wheat_after_eat = wheat - eat_count

        # Remaining villagers (not eating)
        remaining = [v for v in components if id(v) not in group_of]

        # P2: Spawn warriors aggressively
        # Build up to 4 warriors; always spawn if zero warriors
        farmer_pool = [v for v in remaining if v.role == "Farmer" and id(v) not in group_of]
        warrior_pool = [v for v in remaining if v.role == "Warrior" and id(v) not in group_of]
        spawn_pool = farmer_pool + warrior_pool  # prefer farmers

        need_spawn = (total_warriors == 0 or total_villagers < 5 or total_warriors < 4)

        if need_spawn and len(spawn_pool) >= 2 and wheat_after_eat >= 12:
            group_of[id(spawn_pool[0])] = "spawn warrior"
            group_of[id(spawn_pool[1])] = "spawn warrior"
            wheat_after_eat -= 12
            remaining = [v for v in remaining if id(v) not in group_of]

        # P3: Send warriors to cave (ssm <= 2 ensures 1-3 attack steps before return)
        endgame = dragon_hp <= 20
        for v in remaining:
            if id(v) in group_of:
                continue
            if v.role == "Warrior" and v.steps_since_meal <= 2 and v.hp >= 2:
                group_of[id(v)] = "cave"
            elif endgame and v.steps_since_meal <= 2 and v.hp >= 2:
                group_of[id(v)] = "cave"

        # P4: Everyone else farms
        for v in remaining:
            if id(v) not in group_of:
                group_of[id(v)] = "farm"

        for v in components:
            environment.assign_group(v, group_of[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        for v in components:
            if v.steps_since_meal >= 4:
                # Must leave now: travel 1 step → arrive village ssm=5 → eat. Safe.
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                # Too fragile, retreat to avoid being eaten (20% chance)
                environment.assign_group(v, "village")
            else:
                # Attack! Every step with no attack lets dragon regen 5 HP.
                environment.assign_group(v, "attack")