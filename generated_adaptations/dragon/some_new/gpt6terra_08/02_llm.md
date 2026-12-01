Build a small warrior force while keeping farmers productive, then send warriors out fed. Return them from the Cave before their sixth consecutive step without a meal; send them back after eating. Start earlier if time is running short, and take a finishing attack when the available Cave force can kill the Dragon.

Feeding is prioritized over spawning. If there is insufficient wheat to feed everyone who needs it, the strategy farms, but the feeding requirement cannot be guaranteed in that situation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.launched = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = [v for v in villagers if v.role == "Warrior"]
        all_warriors = list(environment.warriors)
        all_farmers = list(environment.farmers)
        wheat = environment.farm.wheat

        # A force already in the Cave should be supported immediately.
        if any(v.location == "Cave" for v in all_warriors + all_farmers):
            self.launched = True

        assignments = {}

        # Feed villagers who would otherwise reach six consecutive
        # steps without a meal. Lower-health villagers get priority.
        urgent = sorted(
            (v for v in villagers if v.steps_since_meal >= 5),
            key=lambda v: (v.hp, -v.steps_since_meal),
        )
        for v in urgent:
            if wheat >= 1:
                assignments[id(v)] = "eat"
                wheat -= 1

        # Before the first expedition, synchronize meals so the warriors
        # can travel and attack together.
        ready_to_launch = (
            len(warriors) >= 6
            or (step >= 15 and len(warriors) >= 2)
            or (step >= 22 and len(warriors) >= 1)
        )

        if not self.launched and ready_to_launch:
            if all(v.steps_since_meal == 0 for v in warriors):
                for v in warriors:
                    assignments[id(v)] = "cave"
                self.launched = True
            else:
                unfed = [v for v in warriors if id(v) not in assignments]
                if wheat >= len(unfed):
                    for v in unfed:
                        assignments[id(v)] = "eat"
                        wheat -= 1

        elif self.launched:
            # Fresh warriors depart; others eat before making the trip.
            for v in warriors:
                if id(v) in assignments:
                    continue
                if v.steps_since_meal == 0:
                    assignments[id(v)] = "cave"
                elif wheat >= 1:
                    assignments[id(v)] = "eat"
                    wheat -= 1

        # Use spare villagers to spawn, but reserve some wheat for meals.
        available = [v for v in villagers if id(v) not in assignments]
        available.sort(
            key=lambda v: (v.role != "Warrior", v.steps_since_meal)
        )

        farmer_count = len(all_farmers)
        warrior_count = len(all_warriors)
        reserve = 2

        while len(available) >= 2:
            if not self.launched and farmer_count < 2 and step < 8:
                spawn_group, cost = "spawn farmer", 10
            elif warrior_count < 7:
                spawn_group, cost = "spawn warrior", 12
            else:
                break

            if wheat < cost + reserve:
                break

            first = available.pop(0)
            second = available.pop(0)
            assignments[id(first)] = spawn_group
            assignments[id(second)] = spawn_group
            wheat -= cost

            if spawn_group == "spawn farmer":
                farmer_count += 1
            else:
                warrior_count += 1

        # Every remaining villager farms, including anyone who could not
        # be fed because there was not enough wheat.
        for v in villagers:
            environment.assign_group(v, assignments.get(id(v), "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if villagers:
            self.launched = True

        # At age 5, attacking would be the sixth consecutive step without
        # food, so count only younger villagers toward a finishing blow.
        potential_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.steps_since_meal < 5
        )
        can_finish = potential_damage >= environment.dragon.hp

        for v in villagers:
            if can_finish and v.steps_since_meal < 5:
                group = "attack"
            elif v.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```