from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        total = n_farmers + n_warriors
        dragon_alive = environment.dragon.hp > 0
        reserve = total + 2  # one meal each + buffer

        assigned = set()

        # 1) Hungry villagers must eat
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))
                total -= 0  # eating consumes wheat handled by environment

        unassigned = [c for c in components if id(c) not in assigned]

        # 2) Continuous warrior spawning: keep the attack stream flowing
        if dragon_alive:
            # spawn warriors while wheat allows (12 per pair)
            while wheat >= reserve + 12 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                wheat -= 12
                unassigned = [c for c in components if id(c) not in assigned]

            # keep the farming base alive: spawn farmers if too few
            if n_farmers < 2 and wheat >= reserve + 10 and len(unassigned) >= 2:
                for c in unassigned[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))
                wheat -= 10
                unassigned = [c for c in components if id(c) not in assigned]

        # 3) Farmers farm, warriors go fight
        for c in unassigned:
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Attack while still able; head home with enough margin to eat
            # (damage is lost only at 6 consecutive steps without food).
            if c.steps_since_meal >= 4 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")