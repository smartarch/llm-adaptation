import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.first_attack_sent = False

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers

        # Categorize all components
        must_eat = []
        should_eat = []
        warriors_ready = []
        farmers_ready = []

        for c in components:
            if c.steps_since_meal >= 5:
                must_eat.append(c)
            elif c.steps_since_meal >= 4:
                should_eat.append(c)
            elif c.role == "Warrior":
                warriors_ready.append(c)
            else:
                farmers_ready.append(c)

        # Assign eaters
        for c in must_eat:
            environment.assign_group(c, "eat")
        for c in should_eat:
            environment.assign_group(c, "eat")

        meals_needed = len(must_eat) + len(should_eat)
        available_wheat = wheat - meals_needed

        # Spawning
        remaining_farmers = list(farmers_ready)

        if total_warriors == 0 and len(remaining_farmers) >= 2 and available_wheat >= 12:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
            available_wheat -= 12
        elif total_villagers < 5 and len(remaining_farmers) >= 2 and available_wheat >= 10:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn farmer")
            remaining_farmers = remaining_farmers[2:]
            available_wheat -= 10
        elif total_warriors < 4 and len(remaining_farmers) >= 2 and available_wheat >= 12:
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
            available_wheat -= 12

        # Warriors to cave or farm
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        if not self.first_attack_sent:
            if total_warriors >= 3 and len(warriors_ready) >= 1:
                for c in warriors_ready:
                    environment.assign_group(c, "cave")
                self.first_attack_sent = True
            else:
                for c in warriors_ready:
                    environment.assign_group(c, "farm")
        else:
            target_in_cave = min(3, total_warriors)
            deficit = max(0, target_in_cave - warriors_in_cave)
            num_to_send = min(deficit, len(warriors_ready))
            for i, c in enumerate(warriors_ready):
                if i < num_to_send:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")

        # Remaining farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "village")
            return

        for c in components:
            if c.role == "Warrior":
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
            else:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 4
                    )
                    if warriors_attacking == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")