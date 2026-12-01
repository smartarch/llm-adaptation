from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
import abc


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        eaters = []
        eaters_soon = []
        warriors_healthy = []
        warriors_weak = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 5:
                eaters.append(c)
            elif c.steps_since_meal >= 4:
                eaters_soon.append(c)
            elif c.role == "Warrior" and c.hp >= 3:
                warriors_healthy.append(c)
            elif c.role == "Warrior":
                warriors_weak.append(c)
            else:
                farmers.append(c)

        # Priority 1: Must eat NOW (will starve otherwise)
        for c in eaters:
            environment.assign_group(c, "eat")

        # Priority 2: Should eat soon (eat if wheat available)
        wheat = environment.farm.wheat
        for c in eaters_soon:
            if wheat >= len(eaters) + len(eaters_soon) + 1:
                environment.assign_group(c, "eat")
            elif c.role == "Warrior" and c.hp >= 4:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Priority 3: Spawn warriors early to build attack force
        spawn_done = False
        available_spawn = warriors_healthy + farmers
        if step <= 6 and len(available_spawn) >= 4 and wheat >= 20:
            # Use 2 villagers to spawn a warrior
            spawn_pair = available_spawn[:2]
            remaining = available_spawn[2:]
            for c in spawn_pair:
                environment.assign_group(c, "spawn warrior")
            spawn_done = True
            # Reassign remaining warriors and farmers
            for c in remaining:
                if c.role == "Warrior" and c.hp >= 3:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
        else:
            # Priority 3: Send healthy warriors to cave for attack
            for c in warriors_healthy:
                environment.assign_group(c, "cave")
            # Priority 4: Farmers stay and produce wheat
            for c in farmers:
                environment.assign_group(c, "farm")
            # Priority 5: Weak warriors farm
            for c in warriors_weak:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Must go back to eat before starving
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Very low HP - retreat to avoid death
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            # Otherwise, attack the Dragon to prevent regen and deal damage
            else:
                environment.assign_group(c, "attack")